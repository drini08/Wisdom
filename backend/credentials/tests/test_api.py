import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from credentials.models import Credential, Opportunity, ProfessionalProfile


@pytest.mark.django_db
def test_issue_credential_creates_demo_registry_record_and_lifecycle_event():
    client = APIClient()
    payload = {
        "recipient_name": "Arben Dervishi",
        "recipient_profile": None,
        "issuing_institution_name": "Kosovo Engineering Institute",
        "qualification_title": "Industrial Safety Certificate",
        "qualification_category": "Professional",
        "country": "XK",
        "issue_date": "2026-11-29",
        "expiration_date": "2028-11-29",
        "qualification_level": 5,
        "description": "Industrial risk and machinery safety.",
        "competencies": ["Hazard Control", "Machinery Safety"],
        "authorized_signatory": "Dr. Mira Gashi",
        "template_key": "editorial",
    }

    response = client.post(reverse("credential-list"), payload, format="json")

    assert response.status_code == 201
    credential = Credential.objects.get(identifier=response.data["identifier"])
    assert credential.registry_record.mode == "demo"
    assert credential.registry_record.confirmed is False
    assert credential.registry_status == "demo"
    assert list(credential.lifecycle_events.values_list("event_type", flat=True)) == ["issued"]


@pytest.mark.django_db
def test_verification_endpoint_labels_demo_evidence_as_not_registry_verified(credential_factory):
    credential = credential_factory(registry_status="demo")
    client = APIClient()

    response = client.get(reverse("credential-verify", args=[credential.identifier]))

    assert response.status_code == 200
    assert response.data["registry_authenticity"]["status"] == "demo_evidence"
    assert response.data["registry_authenticity"]["source"] == "Wisdom demonstration mode"


@pytest.mark.django_db
def test_eligibility_endpoint_recalculates_from_current_credentials(
    credential_factory, profile_factory, opportunity_factory
):
    profile = profile_factory()
    opportunity = opportunity_factory()
    credential_factory(
        profile=profile,
        qualification_title="BSc Electrical Engineering",
        competencies=["Circuit Analysis", "Power Distribution"],
        registry_status="verified",
    )
    client = APIClient()

    first = client.post(
        reverse("evaluate-eligibility"),
        {"profile_id": profile.id, "opportunity_id": opportunity.id},
        format="json",
    )
    assert first.status_code == 200
    assert first.data["status"] == "partially_met"
    assert "safety-certificate" in first.data["mandatory_missing"]

    credential_factory(
        profile=profile,
        qualification_title="Industrial Safety Certificate",
        competencies=["Hazard Control"],
        registry_status="verified",
    )
    second = client.post(
        reverse("evaluate-eligibility"),
        {"profile_id": profile.id, "opportunity_id": opportunity.id},
        format="json",
    )
    assert second.status_code == 200
    assert second.data["status"] == "met"
    assert second.data["mandatory_missing"] == []

