from datetime import date, timedelta
from unittest.mock import Mock, patch

import pytest
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from credentials.models import Credential
from credentials.services.registry import RegistryUnavailable, canonical_checksum


def registry_record(credential, **overrides):
    payload = {**credential.canonical_payload, "status": "active"}
    record = {
        "id": credential.registry_record.tar_id,
        "version": 1,
        "data": payload,
        "checksum": canonical_checksum(payload),
    }
    record.update(overrides)
    return record


@pytest.mark.django_db
def test_external_compellio_tar_can_be_checked_without_local_issuance():
    tar_id = "urn:tar:external:university"
    payload = {
        "type": "Diploma", "issuer": {"name": "Other University"},
        "recipient": {"name": "Other Graduate"},
        "qualification": {"title": "Other Degree"}, "status": "active",
    }
    remote = {"id": tar_id, "data": payload, "checksum": canonical_checksum(payload), "version": 1}
    with patch("credentials.views.RegistryClient.retrieve", return_value=remote) as retrieve:
        response = APIClient().get(reverse("credential-verify", args=[tar_id]))
    retrieve.assert_called_once_with(tar_id)
    assert response.status_code == 200
    assert response.data["credential"] is None
    assert response.data["external_record"]["issuer_name"] == "Other University"
    assert response.data["registry_authenticity"]["status"] == "verified"
    assert response.data["document_integrity"]["status"] == "verified"
    assert response.data["registry_lifecycle"]["status"] == "active"
    assert response.data["issuer_key_proof"]["status"] == "unable_to_determine"
    assert response.data["issuer_trust"]["status"] == "unknown"
    assert response.data["credential_validity"]["status"] == "unable_to_determine"


@pytest.mark.django_db
def test_external_record_with_bad_checksum_cannot_confirm_status():
    tar_id = "urn:tar:external:tampered"
    remote = {"id": tar_id, "data": {"status": "active"}, "checksum": "0xbad", "version": 1}
    with patch("credentials.views.RegistryClient.retrieve", return_value=remote):
        response = APIClient().get(reverse("credential-verify", args=[tar_id]))
    assert response.data["document_integrity"]["status"] == "mismatch"
    assert response.data["registry_lifecycle"]["status"] == "unable_to_determine"
    assert response.data["registry_evidence"]["current_status"] is None


@pytest.mark.django_db
def test_explicit_registry_lookup_handles_tar_collision_with_local_demo_record(credential_factory):
    credential = credential_factory(registry_status="demo")
    # Anvil test chains can reuse the same TAR while serving different records.
    credential.registry_record.tar_id = "urn:tar:collision:one"
    credential.registry_record.mode = "live"
    credential.registry_record.save(update_fields=["tar_id", "mode"])
    tar_id = credential.registry_record.tar_id
    external_payload = {"type": "ExternalDemoDiploma", "status": "active", "credentialId": "EXT-COLLISION"}
    remote = {"id": tar_id, "data": external_payload, "checksum": canonical_checksum(external_payload), "version": 1}
    with patch("credentials.views.RegistryClient.retrieve", return_value=remote):
        checked = APIClient().get(reverse("credential-verify", args=[tar_id]) + "?source=registry")
    assert checked.status_code == 200
    assert checked.data["record_origin"] == "external_registry"
    assert checked.data["credential"] is None
    assert checked.data["document_integrity"]["status"] == "verified"


@pytest.mark.django_db
@override_settings(REGISTRY_MODE="live", ISSUER_API_KEY="test-proof-key")
def test_issued_tar_is_identical_in_passport_listing_detail_and_employer_verification(profile_factory):
    profile = profile_factory()
    registry = {}

    def register(_endpoint, data, headers, timeout):
        import json
        payload = json.loads(data)
        registry.update({"id": "urn:tar:proof:roundtrip", "version": 1, "data": payload, "checksum": canonical_checksum(payload)})
        response = Mock(status_code=201)
        response.json.return_value = registry.copy()
        return response

    client = APIClient()
    with patch("credentials.services.registry.requests.post", side_effect=register):
        issued = client.post(reverse("credential-list"), {
            "recipient_name": profile.name,
            "recipient_profile": profile.id,
            "issuing_institution_name": "Fictional Proof Institute",
            "qualification_title": "Demonstration Diploma",
            "qualification_category": "Academic",
            "country": "XK", "issue_date": "2026-12-05", "qualification_level": 6,
            "description": "A synthetic challenge credential.", "competencies": ["Testing"],
            "authorized_signatory": "Demo Registrar",
        }, format="json", HTTP_X_ISSUER_KEY="test-proof-key", REMOTE_ADDR="198.51.100.91")

    assert issued.status_code == 201
    identifier = issued.data["identifier"]
    expected_tar = registry["id"]
    credential = Credential.objects.get(identifier=identifier)
    assert credential.canonical_payload["demonstration"] is True
    assert issued.data["institution"]["is_demo"] is True
    assert issued.data["registry_reference"] == expected_tar
    passport_records = client.get(reverse("credential-list")).data
    passport_credential = next(item for item in passport_records if item["recipient_profile"] == profile.id)
    assert passport_credential["registry_reference"] == expected_tar
    assert client.get(reverse("credential-detail", args=[identifier])).data["registry_reference"] == expected_tar

    for lookup in (identifier, expected_tar):
        with patch("credentials.views.RegistryClient.retrieve", return_value=registry.copy()) as retrieve:
            checked = client.get(reverse("credential-verify", args=[lookup]))
        retrieve.assert_called_once_with(expected_tar)
        assert checked.status_code == 200
        assert checked.data["credential"]["registry_reference"] == expected_tar
        assert checked.data["registry_evidence"]["tar_id"] == expected_tar
        assert checked.data["registry_evidence"]["credential_tar_id"] == expected_tar
        assert checked.data["registry_evidence"]["reference_match"] is True
        assert checked.data["document_integrity"]["status"] == "verified"
        assert checked.data["registry_lifecycle"]["status"] == "active"
        assert checked.data["issuer_trust"]["status"] == "self_asserted"


@pytest.mark.django_db
@pytest.mark.parametrize("returned_id", [None, "urn:tar:another-record"])
def test_missing_or_different_returned_tar_never_passes_proof(credential_factory, returned_id):
    credential = credential_factory()
    remote = registry_record(credential)
    if returned_id is None:
        del remote["id"]
    else:
        remote["id"] = returned_id
    with patch("credentials.views.RegistryClient.retrieve", return_value=remote), patch("credentials.views.verify_demo_signature") as verify_signature:
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data

    verify_signature.assert_not_called()
    assert checked["registry_authenticity"]["status"] == "mismatch"
    assert checked["document_integrity"]["status"] == "unable_to_determine"
    assert checked["registry_lifecycle"]["status"] == "unable_to_determine"
    assert checked["credential_validity"]["status"] == "unable_to_determine"
    assert checked["registry_evidence"]["tar_id"] == returned_id
    assert checked["registry_evidence"]["reference_match"] is False
    assert checked["registry_evidence"]["current_status"] is None


@pytest.mark.django_db
@pytest.mark.parametrize("change", ["extra_field", "changed_field", "wrong_checksum"])
def test_changed_or_untrusted_content_cannot_pass_integrity_or_registry_status(credential_factory, change):
    credential = credential_factory()
    remote = registry_record(credential)
    if change == "extra_field":
        remote["data"]["accreditation"] = "Invented extra claim"
    elif change == "changed_field":
        remote["data"]["recipient"] = {"name": "Different recipient"}
    remote["checksum"] = "0xbad" if change == "wrong_checksum" else canonical_checksum(remote["data"])
    with patch("credentials.views.RegistryClient.retrieve", return_value=remote), patch("credentials.views.verify_demo_signature") as verify_signature:
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data

    verify_signature.assert_not_called()
    assert checked["registry_authenticity"]["status"] == "verified"
    assert checked["document_integrity"]["status"] == "mismatch"
    assert checked["registry_lifecycle"]["status"] == "unable_to_determine"
    assert checked["credential_validity"]["status"] == "unable_to_determine"
    assert checked["registry_evidence"]["reference_match"] is True
    assert checked["registry_evidence"]["current_status"] is None


@pytest.mark.django_db
@pytest.mark.parametrize("not_found", [False, True])
def test_unavailable_or_missing_registry_has_no_current_registry_status(credential_factory, not_found):
    credential = credential_factory()
    response = {} if not_found else RegistryUnavailable("Registry unavailable")
    with patch("credentials.views.RegistryClient.retrieve", **({"return_value": response} if not_found else {"side_effect": response})):
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data

    assert checked["registry_authenticity"]["status"] == ("not_found" if not_found else "unavailable")
    assert checked["registry_evidence"] is None
    assert checked["registry_lifecycle"]["status"] == "unable_to_determine"
    assert checked["credential_validity"]["status"] == "unable_to_determine"


@pytest.mark.django_db
def test_demo_integrity_is_calculated_and_never_claims_live_registry_status(credential_factory):
    credential = credential_factory(registry_status="demo")
    with patch("credentials.views.RegistryClient.retrieve") as retrieve:
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data
    retrieve.assert_not_called()
    assert checked["credential"]["institution"]["is_demo"] is True
    assert checked["credential"]["institution"]["trust_status"] == "self_asserted"
    assert checked["issuer_trust"]["status"] == "self_asserted"
    assert checked["document_integrity"]["status"] == "verified"
    assert checked["registry_lifecycle"]["status"] == "demo_evidence"

    credential.registry_record.payload = {**credential.canonical_payload, "recipient": {"name": "Changed"}}
    credential.registry_record.save(update_fields=["payload"])
    tampered = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data
    assert tampered["document_integrity"]["status"] == "mismatch"
    assert tampered["registry_lifecycle"]["status"] == "demo_evidence"


@pytest.mark.django_db
def test_live_registry_status_remains_separate_from_expiry(credential_factory):
    credential = credential_factory()
    credential.expiration_date = date.today() - timedelta(days=1)
    credential.canonical_payload = {**credential.canonical_payload, "expires": credential.expiration_date.isoformat()}
    credential.checksum = canonical_checksum(credential.canonical_payload)
    credential.save(update_fields=["expiration_date", "canonical_payload", "checksum"])
    with patch("credentials.views.RegistryClient.retrieve", return_value=registry_record(credential)):
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data
    assert checked["registry_lifecycle"]["status"] == "active"
    assert checked["credential_validity"]["status"] == "expired"


@pytest.mark.django_db
def test_non_demo_issuer_is_not_automatically_classified_as_fictional(credential_factory):
    credential = credential_factory()
    credential.institution.is_demo = False
    credential.institution.trust_status = "unknown"
    credential.institution.save(update_fields=["is_demo", "trust_status"])
    with patch("credentials.views.RegistryClient.retrieve", return_value=registry_record(credential)):
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier])).data
    assert checked["credential"]["institution"]["is_demo"] is False
    assert checked["issuer_trust"]["status"] == "unknown"


@pytest.mark.django_db
@pytest.mark.parametrize("response", [[], {"id": "other-tar"}, {"id": None}, {"data": ["invalid"]}])
def test_malformed_registry_response_never_crashes_or_passes_proof(credential_factory, response):
    credential = credential_factory()
    with patch("credentials.views.RegistryClient.retrieve", return_value=response):
        checked = APIClient().get(reverse("credential-verify", args=[credential.identifier]))
    assert checked.status_code == 200
    assert checked.data["document_integrity"]["status"] != "verified"
    assert checked.data["registry_lifecycle"]["status"] == "unable_to_determine"


@pytest.mark.django_db
def test_history_checks_each_returned_tar_and_handles_invalid_content(credential_factory):
    credential = credential_factory()
    latest = registry_record(credential, version=2)
    original = registry_record(credential)
    history_url = reverse("registry-history", args=[credential.registry_record.tar_id])
    with patch("credentials.views.RegistryClient.retrieve", return_value=latest), patch("credentials.views.RegistryClient.retrieve_version", return_value=original):
        history = APIClient().get(history_url)
    assert history.status_code == 200
    assert history.data["tar_id"] == credential.registry_record.tar_id
    assert [item["version"] for item in history.data["versions"]] == [1, 2]
    assert all(item["integrity"] for item in history.data["versions"])

    wrong_tar = {**original, "id": "urn:tar:other-history"}
    with patch("credentials.views.RegistryClient.retrieve", return_value=latest), patch("credentials.views.RegistryClient.retrieve_version", return_value=wrong_tar):
        rejected = APIClient().get(history_url)
    assert rejected.status_code == 503
    assert "versions" not in rejected.data

    invalid_content = {**original, "data": ["invalid payload"], "checksum": None}
    with patch("credentials.views.RegistryClient.retrieve", return_value=latest), patch("credentials.views.RegistryClient.retrieve_version", return_value=invalid_content):
        unconfirmed = APIClient().get(history_url)
    assert unconfirmed.status_code == 200
    assert unconfirmed.data["versions"][0]["integrity"] is False
    assert unconfirmed.data["versions"][0]["status"] == "unable_to_determine"


@pytest.mark.django_db
@pytest.mark.parametrize("latest", [[], {}, {"id": "urn:tar:another-record", "version": 2}])
def test_history_rejects_a_missing_or_malformed_latest_tar(credential_factory, latest):
    credential = credential_factory()
    with patch("credentials.views.RegistryClient.retrieve", return_value=latest):
        history = APIClient().get(reverse("registry-history", args=[credential.identifier]))
    assert history.status_code == 503
    assert "versions" not in history.data
