from datetime import date
import hmac

from django.conf import settings
from django.db.models import Count, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import (
    Credential,
    CredentialLifecycleEvent,
    EligibilityAssessment,
    Opportunity,
    ProfessionalProfile,
    Qualification,
    QualificationRelationship,
)
from .serializers import (
    CredentialIssueSerializer,
    CredentialSerializer,
    OpportunityCreateSerializer,
    OpportunitySerializer,
    ProfileSerializer,
    QualificationSerializer,
    RelationshipSerializer,
)
from .services.documents import assessment_pdf, credential_pdf
from .services.eligibility import evaluate_requirements
from .services.issuance import issue_credential
from .services.issuer_proof import verify_demo_signature
from .services.intelligence import generate_qualification_intelligence
from .services.registry import RegistryClient, RegistryRejected, RegistryUnavailable, canonical_checksum, verification_result


class RegistryThrottle(AnonRateThrottle):
    scope = "registry"


def issuer_access_error(request):
    if settings.REGISTRY_MODE == "demo":
        return None
    if not settings.ISSUER_API_KEY:
        return Response({"error": {"code": "issuer_not_configured", "message": "Issuer access is not configured."}}, status=503)
    supplied = request.headers.get("X-Issuer-Key", "")
    if not hmac.compare_digest(supplied, settings.ISSUER_API_KEY):
        return Response({"error": {"code": "issuer_unauthorized", "message": "A valid issuer access key is required."}}, status=403)
    return None


def payload_matches_checksum(payload, checksum):
    if not isinstance(payload, dict) or not isinstance(checksum, str) or not checksum:
        return False
    try:
        return canonical_checksum(payload).casefold() == checksum.casefold()
    except (TypeError, ValueError, OverflowError):
        return False


def immutable_payloads_match(first, second):
    """Lifecycle changes may add status; all other canonical content must be identical."""
    if not isinstance(first, dict) or not isinstance(second, dict):
        return False
    try:
        return canonical_checksum({key: value for key, value in first.items() if key != "status"}) == canonical_checksum(
            {key: value for key, value in second.items() if key != "status"}
        )
    except (TypeError, ValueError, OverflowError):
        return False


class CredentialListView(APIView):
    def get_throttles(self):
        if self.request.method == "POST":
            return [RegistryThrottle()]
        return super().get_throttles()

    def get(self, request):
        queryset = Credential.objects.select_related("institution", "qualification", "registry_record")
        search = request.query_params.get("search", "").strip()
        registry_status = request.query_params.get("registry_status", "").strip()
        lifecycle_status = request.query_params.get("lifecycle_status", "").strip()
        if search:
            queryset = queryset.filter(
                Q(identifier__icontains=search)
                | Q(recipient_name__icontains=search)
                | Q(qualification_title__icontains=search)
                | Q(institution__name__icontains=search)
            )
        if registry_status:
            queryset = queryset.filter(registry_status=registry_status)
        if lifecycle_status:
            queryset = queryset.filter(lifecycle_status=lifecycle_status)
        return Response(CredentialSerializer(queryset, many=True).data)

    def post(self, request):
        access_error = issuer_access_error(request)
        if access_error is not None:
            return access_error
        serializer = CredentialIssueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            credential = issue_credential(serializer.validated_data)
        except (RegistryUnavailable, RegistryRejected) as exc:
            return Response({"error": {"code": "registry_unavailable", "message": str(exc)}}, status=503)
        return Response(CredentialSerializer(credential).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def credential_stats(request):
    today = date.today()
    expiring = today.replace(year=today.year + 1)
    return Response({
        "total": Credential.objects.count(),
        "registry_verified": Credential.objects.filter(registry_status="verified").count(),
        "expiring": Credential.objects.filter(expiration_date__gte=today, expiration_date__lte=expiring, lifecycle_status="active").count(),
        "revoked": Credential.objects.filter(lifecycle_status="revoked").count(),
    })


@api_view(["GET"])
def credential_detail(request, identifier):
    credential = get_object_or_404(
        Credential.objects.select_related("institution", "qualification", "registry_record").prefetch_related("lifecycle_events"),
        identifier=identifier,
    )
    data = CredentialSerializer(credential).data
    data["lifecycle_history"] = [
        {"type": event.event_type, "description": event.description, "source": event.source, "created_at": event.created_at}
        for event in credential.lifecycle_events.all()
    ]
    data["relationships"] = RelationshipSerializer(
        QualificationRelationship.objects.filter(Q(source=credential.qualification) | Q(target=credential.qualification)),
        many=True,
    ).data if credential.qualification else []
    return Response(data)


@api_view(["POST"])
def revoke_credential(request, identifier):
    access_error = issuer_access_error(request)
    if access_error is not None:
        return access_error
    credential = get_object_or_404(Credential.objects.select_related("registry_record"), identifier=identifier)
    if credential.lifecycle_status != "active":
        return Response({"error": {"message": "Only active credentials can be revoked."}}, status=409)
    if credential.registry_record.mode != "live":
        return Response({"error": {"message": "Only live Registry credentials can be revoked."}}, status=409)
    payload = {**credential.canonical_payload, "status": "revoked"}
    try:
        remote = RegistryClient(mode="live").update(credential.registry_record.tar_id, payload)
    except (RegistryUnavailable, RegistryRejected) as exc:
        return Response({"error": {"code": "registry_unavailable", "message": str(exc)}}, status=503)
    if (not isinstance(remote, dict) or remote.get("id") != credential.registry_record.tar_id
            or not payload_matches_checksum(payload, remote.get("checksum"))
            or not payload_matches_checksum(remote.get("data"), remote.get("checksum"))):
        return Response({"error": {"code": "registry_mismatch", "message": "Registry update reference or content did not match."}}, status=502)
    credential.lifecycle_status = "revoked"
    credential.save(update_fields=["lifecycle_status"])
    record = credential.registry_record
    record.version = remote["version"]
    record.checksum = remote["checksum"]
    record.payload = remote["data"]
    record.receipt = remote.get("receipt")
    record.save(update_fields=["version", "checksum", "payload", "receipt"])
    CredentialLifecycleEvent.objects.create(
        credential=credential,
        event_type="revoked",
        description=request.data.get("reason", "Credential revoked in Wisdom."),
        source="Compellio Registry",
    )
    return Response(CredentialSerializer(credential).data)


@api_view(["GET"])
def verify_credential(request, identifier):
    if request.query_params.get("source") == "registry":
        if not identifier.startswith("urn:tar:") or len(identifier) > 240:
            return Response({"error": {"message": "Direct Registry lookup requires a Compellio TAR reference."}}, status=400)
        return verify_external_registry_record(identifier)
    credential = Credential.objects.select_related("institution", "registry_record").filter(
        Q(identifier=identifier) | Q(registry_record__tar_id=identifier)
    ).first()
    if credential is None:
        if not identifier.startswith("urn:tar:") or len(identifier) > 240:
            return Response({"error": {"message": "Enter a Wisdom credential ID or a Compellio TAR reference."}}, status=404)
        return verify_external_registry_record(identifier)
    record = credential.registry_record
    issuer_trust = "self_asserted" if credential.institution.is_demo else credential.institution.trust_status
    registry_lifecycle = {"status": "unable_to_determine", "source": "Compellio Registry"}
    if record.mode == "demo":
        result = verification_result(
            expected_checksum=credential.checksum,
            registry_checksum=None,
            registry_available=False,
            lifecycle_status=credential.lifecycle_status,
            issuer_trust=issuer_trust,
        )
        result["registry_authenticity"] = {"status": "demo_evidence", "source": "Wisdom demonstration mode"}
        local_integrity = (
            payload_matches_checksum(credential.canonical_payload, credential.checksum)
            and payload_matches_checksum(record.payload, record.checksum)
            and payload_matches_checksum(record.payload, credential.checksum)
        )
        result["document_integrity"] = {
            "status": "verified" if local_integrity else "mismatch",
            "source": "Wisdom local checksum comparison (no live Registry check)",
        }
        registry_lifecycle = {"status": "demo_evidence", "source": "Wisdom demonstration mode"}
        registry_evidence = None
        issuer_key_proof = {"status": "not_provided", "source": "No live issuer signature"}
    else:
        try:
            remote = RegistryClient(mode="live").retrieve(record.tar_id)
            if not isinstance(remote, dict):
                raise RegistryRejected("Compellio Registry returned an invalid record.")
            latest_payload = remote.get("data")
            remote_tar_id = remote.get("id") if isinstance(remote.get("id"), str) and remote["id"] else None
            reference_match = remote_tar_id == record.tar_id
            original_fields_match = (
                payload_matches_checksum(credential.canonical_payload, credential.checksum)
                and immutable_payloads_match(latest_payload, credential.canonical_payload)
            )
            checksum_matches = payload_matches_checksum(latest_payload, remote.get("checksum"))
            proof_matches = reference_match and checksum_matches and original_fields_match
            remote_status = latest_payload.get("status", "active") if isinstance(latest_payload, dict) else None
            current_status = remote_status if proof_matches and remote_status in ("active", "revoked", "replaced") else None
            result = verification_result(
                expected_checksum=credential.checksum,
                registry_checksum=credential.checksum if proof_matches else None,
                registry_available=True,
                lifecycle_status=current_status or "unable_to_determine",
                issuer_trust=issuer_trust,
            )
            if not remote:
                result["registry_authenticity"]["status"] = "not_found"
            elif not reference_match:
                result["registry_authenticity"]["status"] = "mismatch"
            else:
                result["registry_authenticity"]["status"] = "verified"
                result["document_integrity"]["status"] = "verified" if proof_matches else "mismatch"
            result["credential_validity"]["source"] = "Compellio Registry credential payload"
            if current_status:
                registry_lifecycle = {"status": current_status, "source": "Compellio Registry credential payload"}
            issuer_key_proof = (
                verify_demo_signature(latest_payload, credential.institution)
                if proof_matches
                else {"status": "unable_to_determine", "source": "Credential Registry record did not match"}
            )
            registry_evidence = {
                "tar_id": remote_tar_id,
                "credential_tar_id": record.tar_id,
                "reference_match": reference_match,
                "current_status": current_status,
                "version": remote.get("version"),
                "checksum": remote.get("checksum"),
                "checked_at": timezone.now().isoformat(),
            } if remote else None
        except (RegistryUnavailable, RegistryRejected, TypeError, ValueError):
            result = verification_result(
                expected_checksum=credential.checksum,
                registry_checksum=None,
                registry_available=False,
                lifecycle_status=credential.lifecycle_status,
                issuer_trust=issuer_trust,
            )
            result["credential_validity"]["status"] = "unable_to_determine"
            registry_evidence = None
            issuer_key_proof = {"status": "unavailable", "source": "Compellio Registry + Ed25519"}
    if credential.expiration_date and credential.expiration_date < date.today() and result["credential_validity"]["status"] == "active":
        result["credential_validity"] = {"status": "expired", "source": "Wisdom application database"}
    return Response({"credential": CredentialSerializer(credential).data, "registry_evidence": registry_evidence, "registry_lifecycle": registry_lifecycle, "issuer_key_proof": issuer_key_proof, **result})


def verify_external_registry_record(tar_id):
    """Read an independently issued TAR without importing or endorsing its claims."""
    try:
        remote = RegistryClient(mode="live").retrieve(tar_id)
    except (RegistryUnavailable, RegistryRejected, TypeError, ValueError) as exc:
        return Response({"error": {"message": str(exc)}}, status=503)
    if not remote:
        return Response({"error": {"message": "No record was found for this Compellio TAR reference."}}, status=404)
    if not isinstance(remote, dict):
        return Response({"error": {"message": "The Registry returned an invalid record."}}, status=502)

    returned_id = remote.get("id") if isinstance(remote.get("id"), str) else None
    reference_match = returned_id == tar_id
    payload = remote.get("data")
    checksum_matches = payload_matches_checksum(payload, remote.get("checksum"))
    evidence_matches = reference_match and checksum_matches
    status_value = payload.get("status") if isinstance(payload, dict) else None
    current_status = status_value if evidence_matches and status_value in ("active", "revoked", "replaced") else None

    def claimed_name(value):
        if isinstance(value, dict):
            value = value.get("name")
        return value[:160] if isinstance(value, str) and value.strip() else None

    qualification = payload.get("qualification") if isinstance(payload, dict) else None
    title = qualification.get("title") if isinstance(qualification, dict) else None
    if not isinstance(title, str) or not title.strip():
        title = payload.get("title") if isinstance(payload, dict) else None
    document_type = payload.get("type") if isinstance(payload, dict) else None
    external_record = {
        "title": title[:160] if isinstance(title, str) and title.strip() else None,
        "recipient_name": claimed_name(payload.get("recipient")) if isinstance(payload, dict) else None,
        "issuer_name": claimed_name(payload.get("issuer")) if isinstance(payload, dict) else None,
        "document_type": document_type[:100] if isinstance(document_type, str) else None,
        "is_demo": payload.get("demonstration") is True if isinstance(payload, dict) else False,
    }
    return Response({
        "record_origin": "external_registry",
        "credential": None,
        "external_record": external_record,
        "registry_evidence": {
            "tar_id": returned_id,
            "credential_tar_id": tar_id,
            "reference_match": reference_match,
            "current_status": current_status,
            "version": remote.get("version"),
            "checksum": remote.get("checksum"),
            "checked_at": timezone.now().isoformat(),
        },
        "registry_authenticity": {"status": "verified" if reference_match else "mismatch", "source": "Compellio Registry TAR response"},
        "document_integrity": {"status": "verified" if evidence_matches else "mismatch" if reference_match else "unable_to_determine", "source": "Compellio Registry payload checksum; original diploma not compared"},
        "registry_lifecycle": {"status": current_status or "unable_to_determine", "source": "Compellio Registry payload"},
        "credential_validity": {"status": "unable_to_determine", "source": "No independent diploma or issuer check"},
        "issuer_key_proof": {"status": "unable_to_determine", "source": "No independently verified issuer key"},
        "issuer_trust": {"status": "unknown", "source": "No independent institution assurance"},
    })


@api_view(["GET"])
def registry_history(request, identifier):
    credential = get_object_or_404(
        Credential.objects.select_related("registry_record"),
        Q(identifier=identifier) | Q(registry_record__tar_id=identifier),
    )
    record = credential.registry_record
    if record.mode != "live":
        return Response({"versions": [], "message": "Demonstration records have no Compellio version history."})
    registry = RegistryClient(mode="live")
    try:
        latest = registry.retrieve(record.tar_id)
        if not isinstance(latest, dict) or latest.get("id") != record.tar_id:
            raise RegistryRejected("The Registry history TAR reference did not match.")
        latest_version = latest.get("version")
        if not isinstance(latest_version, int) or isinstance(latest_version, bool) or latest_version < 1:
            raise RegistryRejected("The Registry history version was missing or invalid.")
        versions = []
        for version in range(max(1, latest_version - 29), latest_version + 1):
            item = latest if version == latest_version else registry.retrieve_version(record.tar_id, version)
            if not isinstance(item, dict) or item.get("id") != record.tar_id or item.get("version") != version:
                raise RegistryRejected("A Registry history version did not match the requested TAR and version.")
            data = item.get("data")
            integrity = payload_matches_checksum(data, item.get("checksum"))
            lifecycle = data.get("status", "active") if integrity else None
            versions.append({
                "version": version,
                "status": lifecycle if lifecycle in ("active", "revoked", "replaced") else "unable_to_determine",
                "checksum": item.get("checksum"),
                "integrity": integrity,
            })
        return Response({"tar_id": record.tar_id, "versions": versions})
    except (RegistryUnavailable, RegistryRejected, ValueError, TypeError) as exc:
        return Response({"error": {"code": "registry_unavailable", "message": str(exc)}}, status=503)


@api_view(["GET"])
def certificate_download(request, identifier):
    credential = get_object_or_404(Credential.objects.select_related("institution", "registry_record"), identifier=identifier)
    return FileResponse(
        credential_pdf(credential),
        as_attachment=request.query_params.get("download") == "1",
        filename=f"{identifier}.pdf",
        content_type="application/pdf",
    )


@api_view(["GET"])
def profiles(request):
    queryset = ProfessionalProfile.objects.annotate(credential_count=Count("credentials"))
    return Response(ProfileSerializer(queryset, many=True).data)


@api_view(["GET"])
def qualifications(request):
    queryset = Qualification.objects.select_related("institution").prefetch_related("competencies")
    return Response(QualificationSerializer(queryset, many=True).data)


@api_view(["GET"])
def qualification_graph(request):
    qualifications_qs = Qualification.objects.select_related("institution").prefetch_related("competencies")
    return Response({
        "qualifications": QualificationSerializer(qualifications_qs, many=True).data,
        "relationships": RelationshipSerializer(QualificationRelationship.objects.select_related("source", "target"), many=True).data,
    })


@api_view(["GET"])
def compare_qualifications(request):
    ids = [request.query_params.get("first"), request.query_params.get("second")]
    if not all(ids):
        return Response({"error": {"message": "Select two qualifications."}}, status=400)
    items = [get_object_or_404(Qualification.objects.prefetch_related("competencies"), pk=value) for value in ids]
    competency_sets = [{item.name for item in qualification.competencies.all()} for qualification in items]
    return Response({
        "qualifications": QualificationSerializer(items, many=True).data,
        "shared_competencies": sorted(competency_sets[0] & competency_sets[1]),
        "distinct_competencies": [sorted(competency_sets[0] - competency_sets[1]), sorted(competency_sets[1] - competency_sets[0])],
        "equivalence": {"status": "informational_only", "message": "Similarity does not establish official or legal equivalence."},
    })


@api_view(["POST"])
def explain_qualification(request, qualification_id):
    qualification = get_object_or_404(Qualification.objects.prefetch_related("competencies"), pk=qualification_id)
    try:
        return Response({"source": "Gemini", "suggestion": generate_qualification_intelligence(qualification)})
    except RuntimeError as exc:
        return Response({"error": {"code": "ai_not_configured", "message": str(exc)}}, status=503)
    except (ValueError, TypeError) as exc:
        return Response({"error": {"code": "invalid_ai_response", "message": "Gemini returned a response that Wisdom could not safely use."}}, status=502)


class OpportunityListView(APIView):
    def get(self, request):
        queryset = Opportunity.objects.prefetch_related("requirement_groups__requirements")
        return Response(OpportunitySerializer(queryset, many=True).data)

    def post(self, request):
        serializer = OpportunityCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        opportunity = serializer.save()
        return Response(OpportunitySerializer(opportunity).data, status=201)


@api_view(["POST"])
def evaluate_eligibility(request):
    profile = get_object_or_404(ProfessionalProfile, pk=request.data.get("profile_id"))
    opportunity = get_object_or_404(Opportunity.objects.prefetch_related("requirement_groups__requirements"), pk=request.data.get("opportunity_id"))
    requirements = [requirement for group in opportunity.requirement_groups.all() for requirement in group.requirements.all()]
    credentials = profile.credentials.select_related("institution", "qualification")
    credential_data = [
        {
            "credential_id": item.identifier,
            "qualification": item.qualification_title,
            "qualification_level": item.qualification_level,
            "competencies": item.competency_snapshot,
            "issuer": item.institution.name,
            "registry_verified": item.registry_status == "verified",
            "valid": item.lifecycle_status == "active" and (not item.expiration_date or item.expiration_date >= date.today()),
        }
        for item in credentials
    ]
    requirement_data = [
        {"id": item.key, "kind": item.kind, "value": item.value, "mandatory": item.mandatory, "label": item.label}
        for item in requirements
    ]
    result = evaluate_requirements(requirement_data, credential_data)
    labels = {item.key: item.label for item in requirements}
    result["mandatory_satisfied_labels"] = [labels[key] for key in result["mandatory_satisfied"]]
    result["mandatory_missing_labels"] = [labels[key] for key in result["mandatory_missing"]]
    result["pathway"] = [f"Complete: {labels[key]}" for key in result["mandatory_missing"]]
    result["profile"] = ProfileSerializer(profile).data
    result["opportunity"] = OpportunitySerializer(opportunity).data
    result["credentials_evaluated"] = CredentialSerializer(credentials, many=True).data
    assessment = EligibilityAssessment.objects.create(profile=profile, opportunity=opportunity, status=result["status"], snapshot=result)
    result["assessment_id"] = assessment.id
    return Response(result)


@api_view(["GET"])
def assessment_report(request, assessment_id):
    assessment = get_object_or_404(EligibilityAssessment.objects.select_related("profile", "opportunity"), pk=assessment_id)
    return FileResponse(assessment_pdf(assessment), as_attachment=True, filename=f"wisdom-assessment-{assessment_id}.pdf", content_type="application/pdf")


@api_view(["GET"])
def health(request):
    from django.conf import settings
    return Response({"status": "ok", "registry_mode": RegistryClient().mode, "gemini_configured": bool(settings.GEMINI_API_KEY), "timestamp": timezone.now()})

