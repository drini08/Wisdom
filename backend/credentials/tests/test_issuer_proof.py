from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from django.test import override_settings

from credentials.models import Institution
from credentials.services.issuance import build_payload
from credentials.services.issuer_proof import attach_demo_signature, bootstrap_demo_key, verify_demo_signature
from credentials.services.registry import canonical_checksum


class MemoryRegistry:
    mode = "live"

    def __init__(self):
        self.records = {}

    def register(self, payload):
        tar_id = "urn:tar:test:issuer-key"
        record = {"id": tar_id, "data": payload, "checksum": canonical_checksum(payload), "confirmed": True}
        self.records[tar_id] = record
        return record

    def retrieve(self, tar_id):
        return self.records.get(tar_id, {})


@pytest.mark.django_db
def test_demo_signature_checks_both_registry_key_and_signed_fields():
    institution = Institution.objects.create(name="Fictional Engineering School", country="XK")
    registry = MemoryRegistry()
    with TemporaryDirectory() as directory, override_settings(DEMO_ISSUER_KEY_DIR=Path(directory)):
        key = bootstrap_demo_key(institution, registry)
        assert bootstrap_demo_key(institution, registry).pk == key.pk
        values = {
            "recipient_name": "Sample Student", "issuing_institution_name": institution.name,
            "qualification_title": "Demo Diploma", "qualification_category": "Academic",
            "country": "XK", "issue_date": date(2026, 12, 2), "qualification_level": 6,
            "description": "Synthetic record", "competencies": ["Testing"],
            "authorized_signatory": "Demo Operator",
        }
        signed = attach_demo_signature(build_payload("WIS-TEST-SIGNED", values), institution)
        assert signed["demonstration"] is True
        result = verify_demo_signature(signed, institution, registry)
        assert result["status"] == "verified"
        assert result["tar_id"] == key.tar_id

        changed = {**signed, "recipient": {"name": "Changed Student"}}
        assert verify_demo_signature(changed, institution, registry)["status"] == "mismatch"

        revoked = {**signed, "status": "revoked"}
        assert verify_demo_signature(revoked, institution, registry)["status"] == "verified"

        registry.records[key.tar_id]["id"] = "urn:tar:different-key"
        assert verify_demo_signature(signed, institution, registry)["status"] == "mismatch"
        del registry.records[key.tar_id]["id"]
        assert verify_demo_signature(signed, institution, registry)["status"] == "mismatch"
        registry.records[key.tar_id]["id"] = key.tar_id

        registry.records[key.tar_id]["data"] = {**registry.records[key.tar_id]["data"], "publicKey": "tampered"}
        assert verify_demo_signature(signed, institution, registry)["status"] == "mismatch"
