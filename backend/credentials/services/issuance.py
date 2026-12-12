import secrets
from datetime import datetime

from django.db import transaction

from credentials.models import (
    Competency,
    Credential,
    CredentialLifecycleEvent,
    CredentialTemplate,
    Institution,
    Qualification,
    RegistryRecord,
)
from credentials.services.registry import RegistryClient, RegistryRejected, RegistryUnavailable, canonical_checksum
from credentials.services.issuer_proof import attach_demo_signature


def _identifier(issue_date):
    return f"WIS-{issue_date.year}-{secrets.token_hex(4).upper()}"


def build_payload(identifier, values, *, demonstration=True):
    return {
        "@context": "https://wisdom.credentials.example/context/v1",
        "type": "WisdomCredential",
        "demonstration": demonstration,
        "credentialId": identifier,
        "recipient": {"name": values["recipient_name"]},
        "issuer": {"name": values["issuing_institution_name"], "country": values["country"]},
        "qualification": {
            "title": values["qualification_title"],
            "category": values["qualification_category"],
            "level": values["qualification_level"],
            "description": values["description"],
            "competencies": sorted(set(values["competencies"])),
        },
        "issued": values["issue_date"].isoformat(),
        "expires": values.get("expiration_date").isoformat() if values.get("expiration_date") else None,
        "authorizedSignatory": values["authorized_signatory"],
    }


@transaction.atomic
def issue_credential(values, registry_client=None):
    registry_client = registry_client or RegistryClient()
    institution, _ = Institution.objects.get_or_create(
        name=values["issuing_institution_name"],
        defaults={"country": values["country"], "trust_status": "self_asserted", "is_demo": True},
    )
    if institution.country != values["country"]:
        raise RegistryRejected("The issuer country does not match its registered profile.")
    qualification, _ = Qualification.objects.get_or_create(
        title=values["qualification_title"],
        jurisdiction=values["country"],
        defaults={
            "institution": institution,
            "category": values["qualification_category"],
            "level": values["qualification_level"],
            "description": values["description"],
            "professional_fields": [],
            "is_demo": institution.is_demo,
        },
    )
    competency_names = sorted(set(values["competencies"]))
    for name in competency_names:
        competency, _ = Competency.objects.get_or_create(name=name)
        qualification.competencies.add(competency)
    template = CredentialTemplate.objects.filter(key=values.get("template_key", "editorial"), is_active=True).first()
    identifier = _identifier(values["issue_date"])
    payload = build_payload(identifier, values, demonstration=institution.is_demo)
    if registry_client.mode == "live":
        payload = attach_demo_signature(payload, institution)
    checksum = canonical_checksum(payload)

    credential = Credential.objects.create(
        identifier=identifier,
        recipient_name=values["recipient_name"],
        recipient_profile=values.get("recipient_profile"),
        institution=institution,
        qualification=qualification,
        template=template,
        qualification_title=values["qualification_title"],
        qualification_category=values["qualification_category"],
        country=values["country"],
        issue_date=values["issue_date"],
        expiration_date=values.get("expiration_date"),
        qualification_level=values["qualification_level"],
        description=values["description"],
        competency_snapshot=competency_names,
        authorized_signatory=values["authorized_signatory"],
        canonical_payload=payload,
        checksum=checksum,
        registry_status="pending",
    )
    registry_data = registry_client.register(payload)
    if not isinstance(registry_data, dict) or (registry_client.mode == "live" and registry_data.get("confirmed") is not True):
        raise RegistryRejected("Compellio Registry did not confirm registration.")
    registry_status = "verified" if registry_data.get("confirmed") is True else "demo"
    if not isinstance(registry_data.get("id"), str) or not registry_data["id"].strip():
        raise RegistryRejected("Compellio Registry did not return a TAR reference.")
    if registry_status == "verified":
        remote_checksum = registry_data.get("checksum")
        if not isinstance(remote_checksum, str) or remote_checksum.casefold() != checksum.casefold():
            raise RegistryRejected("Compellio Registry returned a different checksum.")
        remote_payload = registry_data.get("data")
        try:
            content_matches = isinstance(remote_payload, dict) and canonical_checksum(remote_payload) == checksum
        except (TypeError, ValueError, OverflowError):
            content_matches = False
        if not content_matches:
            raise RegistryRejected("Compellio Registry returned different credential content.")
    if RegistryRecord.objects.filter(tar_id=registry_data["id"]).exists():
        raise RegistryRejected(
            "The Registry returned a TAR already linked to a local credential. "
            "The local Registry state may have been reset; use a fresh demo workspace."
        )
    credential.registry_status = registry_status
    credential.save(update_fields=["registry_status"])
    RegistryRecord.objects.create(
        credential=credential,
        tar_id=registry_data["id"],
        receipt=registry_data.get("receipt"),
        checksum=registry_data.get("checksum", checksum),
        version=registry_data.get("version", 1),
        payload=registry_data.get("data", payload),
        mode=registry_data.get("mode", "demo"),
        confirmed=registry_data.get("confirmed", False),
        error_message=registry_data.get("error", ""),
    )
    CredentialLifecycleEvent.objects.create(
        credential=credential,
        event_type="issued",
        description=f"Credential issued with {registry_status} registry state.",
        source="Wisdom issuance service",
    )
    return credential

