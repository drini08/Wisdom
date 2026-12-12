import hashlib
import json

import pytest
import requests
from unittest.mock import patch
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from credentials.models import Credential, Opportunity, ProfessionalProfile
from credentials.services.registry import canonical_checksum


@pytest.mark.django_db
@override_settings(REGISTRY_MODE="demo")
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
@override_settings(REGISTRY_MODE="live", ISSUER_API_KEY="test-issuer-key")
def test_live_issuance_requires_registry_confirmation():
    payload = {
        "recipient_name": "Elira Kelmendi", "issuing_institution_name": "Test University",
        "qualification_title": "BSc Software Engineering", "qualification_category": "Academic",
        "country": "XK", "issue_date": "2026-11-29", "qualification_level": 6,
        "description": "Software engineering degree.", "competencies": ["Programming"],
        "authorized_signatory": "Dean Example",
    }
    client = APIClient()
    with patch("credentials.services.registry.requests.post", side_effect=requests.ConnectionError("Registry unavailable")):
        failed = client.post(reverse("credential-list"), payload, format="json", HTTP_X_ISSUER_KEY="test-issuer-key")
    assert failed.status_code == 503
    assert Credential.objects.count() == 0

    def registry_post(_endpoint, data, headers, timeout):
        from unittest.mock import Mock
        response = Mock(status_code=201)
        response.json.return_value = {"id": "urn:tar:live-example", "version": 1, "checksum": "0x" + hashlib.sha256(data).hexdigest(), "data": json.loads(data)}
        return response

    with patch("credentials.services.registry.requests.post", side_effect=registry_post):
        issued = client.post(reverse("credential-list"), payload, format="json", HTTP_X_ISSUER_KEY="test-issuer-key")
    assert issued.status_code == 201
    assert issued.data["registry_status"] == "verified"
    assert issued.data["registry_reference"] == "urn:tar:live-example"

    with patch("credentials.services.registry.requests.post", side_effect=registry_post):
        duplicate = client.post(reverse("credential-list"), payload, format="json", HTTP_X_ISSUER_KEY="test-issuer-key")
    assert duplicate.status_code == 503
    assert "already linked" in duplicate.data["error"]["message"]
    assert Credential.objects.count() == 1


@pytest.mark.django_db
@override_settings(REGISTRY_MODE="live", ISSUER_API_KEY="test-issuer-key")
def test_issuance_rate_limit_does_not_block_credential_reads():
    client = APIClient()
    address = {"REMOTE_ADDR": "198.51.100.73"}
    for _ in range(20):
        assert client.post(reverse("credential-list"), {}, format="json", **address).status_code == 403

    limited = client.post(reverse("credential-list"), {}, format="json", **address)
    assert limited.status_code == 429
    assert "Too many requests" in limited.data["error"]["message"]
    assert client.get(reverse("credential-list"), **address).status_code == 200


@pytest.mark.django_db
def test_verification_endpoint_labels_demo_evidence_as_not_registry_verified(credential_factory):
    credential = credential_factory(registry_status="demo")
    client = APIClient()

    response = client.get(reverse("credential-verify", args=[credential.identifier]))

    assert response.status_code == 200
    assert response.data["registry_authenticity"]["status"] == "demo_evidence"
    assert response.data["registry_authenticity"]["source"] == "Wisdom demonstration mode"


@pytest.mark.django_db
def test_seeded_fictional_issuer_does_not_claim_independent_authority():
    call_command("seed_demo", verbosity=0)
    response = APIClient().get(reverse("credential-verify", args=["WIS-DEMO-ELECTRICAL"]))

    assert response.status_code == 200
    assert response.data["issuer_trust"]["status"] == "self_asserted"


@pytest.mark.django_db
def test_certificate_opens_inline_and_can_be_downloaded(credential_factory):
    credential = credential_factory(registry_status="demo")
    client = APIClient()
    url = reverse("credential-certificate", args=[credential.identifier])

    opened = client.get(url)
    assert opened.status_code == 200
    assert opened["Content-Type"] == "application/pdf"
    assert opened["Content-Disposition"].startswith("inline;")
    assert b"".join(opened.streaming_content).startswith(b"%PDF-")

    downloaded = client.get(f"{url}?download=1")
    assert downloaded.status_code == 200
    assert downloaded["Content-Disposition"].startswith("attachment;")


@pytest.mark.django_db
@override_settings(REGISTRY_MODE="live", ISSUER_API_KEY="test-issuer-key")
def test_live_revoke_updates_registry_and_verification_reads_latest(credential_factory):
    credential = credential_factory()
    credential.canonical_payload = {"credentialId": credential.identifier, "recipient": {"name": credential.recipient_name}}
    credential.checksum = canonical_checksum(credential.canonical_payload)
    credential.save(update_fields=["canonical_payload", "checksum"])
    revoked_payload = {**credential.canonical_payload, "status": "revoked"}
    remote = {"id": credential.registry_record.tar_id, "version": 2, "checksum": canonical_checksum(revoked_payload), "data": revoked_payload, "receipt": "receipt-2"}
    client = APIClient()

    denied = client.post(reverse("credential-revoke", args=[credential.identifier]), {}, format="json")
    assert denied.status_code == 403
    assert Credential.objects.get(pk=credential.pk).lifecycle_status == "active"

    with patch("credentials.views.RegistryClient.update", return_value=remote) as update:
        changed = client.post(reverse("credential-revoke", args=[credential.identifier]), {}, format="json", HTTP_X_ISSUER_KEY="test-issuer-key")
    assert changed.status_code == 200
    update.assert_called_once_with(credential.registry_record.tar_id, revoked_payload)
    credential.refresh_from_db()
    assert credential.lifecycle_status == "revoked"
    assert credential.registry_record.version == 2

    with patch("credentials.views.RegistryClient.retrieve", return_value=remote):
        checked = client.get(reverse("credential-verify", args=[credential.identifier]))
    assert checked.status_code == 200
    assert checked.data["registry_authenticity"]["status"] == "verified"
    assert checked.data["document_integrity"]["status"] == "verified"
    assert checked.data["credential_validity"]["status"] == "revoked"
    assert checked.data["registry_evidence"]["version"] == 2
    assert checked.data["registry_evidence"]["tar_id"] == credential.registry_record.tar_id
    assert checked.data["registry_evidence"]["credential_tar_id"] == credential.registry_record.tar_id
    assert checked.data["registry_evidence"]["reference_match"] is True
    assert checked.data["registry_evidence"]["current_status"] == "revoked"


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

