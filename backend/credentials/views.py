from datetime import date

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
from .services.intelligence import generate_qualification_intelligence
from .services.registry import RegistryClient, RegistryUnavailable, verification_result


class RegistryThrottle(AnonRateThrottle):
    scope = "registry"


class CredentialListView(APIView):
    throttle_classes = [RegistryThrottle]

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
        serializer = CredentialIssueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        credential = issue_credential(serializer.validated_data)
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
    credential = get_object_or_404(Credential, identifier=identifier)
    if credential.lifecycle_status != "active":
        return Response({"error": {"message": "Only active credentials can be revoked."}}, status=409)
    credential.lifecycle_status = "revoked"
    credential.save(update_fields=["lifecycle_status"])
    CredentialLifecycleEvent.objects.create(
        credential=credential,
        event_type="revoked",
        description=request.data.get("reason", "Credential revoked in Wisdom."),
        source="Wisdom application database",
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
    else:
        try:
            remote = RegistryClient(mode="live").retrieve(record.tar_id)
            result = verification_result(
                expected_checksum=credential.checksum,
                registry_checksum=remote.get("checksum"),
                registry_available=True,
                lifecycle_status=credential.lifecycle_status,
                issuer_trust=credential.institution.trust_status,
            )
        except RegistryUnavailable:
            result = verification_result(
                expected_checksum=credential.checksum,
                registry_checksum=None,
                registry_available=False,
                lifecycle_status=credential.lifecycle_status,
                issuer_trust=credential.institution.trust_status,
            )
    if credential.expiration_date and credential.expiration_date < date.today():
        result["credential_validity"] = {"status": "expired", "source": "Wisdom application database"}
    return Response({"credential": CredentialSerializer(credential).data, **result})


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

