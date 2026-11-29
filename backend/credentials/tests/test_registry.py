from credentials.services.registry import canonical_checksum, verification_result


def test_checksum_is_stable_across_json_key_order():
    first = {"holder": "Elira Kelmendi", "type": "Diploma", "level": 6}
    second = {"level": 6, "type": "Diploma", "holder": "Elira Kelmendi"}

    assert canonical_checksum(first) == canonical_checksum(second)
    assert canonical_checksum(first) == "0x228c3ec5611396e5d6e6cf21d308fcc6a19196d04377179df9573f693d4a4ffe"


def test_verification_separates_registry_from_wisdom_validity():
    result = verification_result(
        expected_checksum="0x1234",
        registry_checksum="0x1234",
        registry_available=True,
        lifecycle_status="revoked",
        issuer_trust="self_asserted",
    )

    assert result == {
        "registry_authenticity": {"status": "verified", "source": "Compellio Registry"},
        "document_integrity": {"status": "verified", "source": "Wisdom checksum comparison"},
        "credential_validity": {"status": "revoked", "source": "Wisdom application database"},
        "issuer_trust": {"status": "self_asserted", "source": "Wisdom application database"},
    }


def test_unavailable_registry_never_reports_verified():
    result = verification_result(
        expected_checksum="0x1234",
        registry_checksum=None,
        registry_available=False,
        lifecycle_status="active",
        issuer_trust="verified_institution",
    )

    assert result["registry_authenticity"]["status"] == "unavailable"
    assert result["document_integrity"]["status"] == "unable_to_determine"

