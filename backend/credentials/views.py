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
    if remote.get("checksum", "").casefold() != canonical_checksum(payload).casefold():
        return Response({"error": {"code": "registry_mismatch", "message": "Registry update checksum did not match."}}, status=502)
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
    credential = get_object_or_404(Credential.objects.select_related("institution", "registry_record"), identifier=identifier)
    record = credential.registry_record
    if record.mode == "demo":
        result = verification_result(
            expected_checksum=credential.checksum,
            registry_checksum=None,
            registry_available=False,
            lifecycle_status=credential.lifecycle_status,
            issuer_trust=credential.institution.trust_status,
        )
        result["registry_authenticity"] = {"status": "demo_evidence", "source": "Wisdom demonstration mode"}
        result["document_integrity"] = {"status": "verified", "source": "Wisdom local cryptographic evidence"}
        registry_evidence = None
        issuer_key_proof = {"status": "not_provided", "source": "No live issuer signature"}
    else:
        try:
            remote = RegistryClient(mode="live").retrieve(record.tar_id)
            latest_payload = remote.get("data") or {}
            original_fields_match = all(latest_payload.get(key) == value for key, value in credential.canonical_payload.items())
            checksum_matches = bool(remote.get("checksum")) and canonical_checksum(latest_payload).casefold() == remote["checksum"].casefold()
            remote_status = latest_payload.get("status", "active")
            result = verification_result(
                expected_checksum=credential.checksum,
                registry_checksum=credential.checksum if checksum_matches and original_fields_match else "mismatch",
                registry_available=True,
                lifecycle_status=remote_status if remote_status in ("active", "revoked", "replaced") else "unknown",
                issuer_trust=credential.institution.trust_status,
            )
            if not remote:
                result["registry_authenticity"]["status"] = "not_found"
                result["document_integrity"]["status"] = "unable_to_determine"
                result["credential_validity"]["status"] = "unable_to_determine"
            elif not checksum_matches or not original_fields_match:
                result["registry_authenticity"]["status"] = "mismatch"
                result["document_integrity"]["status"] = "mismatch"
                result["credential_validity"]["status"] = "unable_to_determine"
            issuer_key_proof = (
                verify_demo_signature(latest_payload, credential.institution)
                if remote and checksum_matches and original_fields_match
                else {"status": "unable_to_determine", "source": "Credential Registry record did not match"}
            )
            registry_evidence = {"tar_id": record.tar_id, "version": remote.get("version"), "checksum": remote.get("checksum"), "checked_at": timezone.now().isoformat()} if remote else None
        except (RegistryUnavailable, RegistryRejected):
            result = verification_result(
                expected_checksum=credential.checksum,
                registry_checksum=None,
                registry_available=False,
                lifecycle_status=credential.lifecycle_status,
                issuer_trust=credential.institution.trust_status,
            )
            result["credential_validity"]["status"] = "unable_to_determine"
            registry_evidence = None
            issuer_key_proof = {"status": "unavailable", "source": "Compellio Registry + Ed25519"}
    if credential.expiration_date and credential.expiration_date < date.today() and result["credential_validity"]["status"] == "active":
        result["credential_validity"] = {"status": "expired", "source": "Wisdom application database"}
    return Response({"credential": CredentialSerializer(credential).data, "registry_evidence": registry_evidence, "issuer_key_proof": issuer_key_proof, **result})


@api_view(["GET"])
def registry_history(request, identifier):
    credential = get_object_or_404(Credential.objects.select_related("registry_record"), identifier=identifier)
    record = credential.registry_record
    if record.mode != "live":
        return Response({"versions": [], "message": "Demonstration records have no Compellio version history."})
    registry = RegistryClient(mode="live")
    try:
        latest = registry.retrieve(record.tar_id)
        latest_version = int(latest.get("version", 0))
        versions = []
        for version in range(max(1, latest_version - 29), latest_version + 1):
            item = latest if version == latest_version else registry.retrieve_version(record.tar_id, version)
            data = item.get("data", {})
            versions.append({"version": version, "status": data.get("status", "active"), "checksum": item.get("checksum"), "integrity": bool(item.get("checksum")) and canonical_checksum(data).casefold() == item["checksum"].casefold()})
        return Response({"tar_id": record.tar_id, "versions": versions})
    except (RegistryUnavailable, RegistryRejected, ValueError) as exc:
        return Response({"error": {"code": "registry_unavailable", "message": str(exc)}}, status=503)


@api_view(["GET"])
def certificate_download(request, identifier):
    credential = get_object_or_404(Credential, identifier=identifier)
    return FileResponse(credential_pdf(credential), as_attachment=True, filename=f"{identifier}.pdf", content_type="application/pdf")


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

