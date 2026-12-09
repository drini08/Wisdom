from datetime import date

import pytest

from credentials.models import (
    Competency,
    Credential,
    Institution,
    Opportunity,
    ProfessionalProfile,
    Qualification,
    RegistryRecord,
    Requirement,
    RequirementGroup,
)
from credentials.services.issuance import build_payload
from credentials.services.registry import canonical_checksum


@pytest.fixture
def profile_factory():
    def create(**overrides):
        values = {
            "name": "Arben Dervishi",
            "headline": "Electrical engineer",
            "country": "XK",
            "profile_key": "arben",
        }
        values.update(overrides)
        return ProfessionalProfile.objects.create(**values)
    return create


@pytest.fixture
def credential_factory():
    sequence = {"value": 0}

    def create(
        *,
        profile=None,
        qualification_title="BSc Electrical Engineering",
        competencies=None,
        registry_status="verified",
    ):
        sequence["value"] += 1
        institution, _ = Institution.objects.get_or_create(
            name="Kosovo Engineering Institute",
            defaults={"country": "XK", "trust_status": "verified_institution"},
        )
        qualification, _ = Qualification.objects.get_or_create(
            title=qualification_title,
            jurisdiction="XK",
            defaults={
                "institution": institution,
                "category": "Professional",
                "level": 6,
                "description": qualification_title,
            },
        )
        for title in competencies or []:
            competency, _ = Competency.objects.get_or_create(name=title)
            qualification.competencies.add(competency)
        payload = build_payload(f"WIS-TEST-{sequence['value']:03d}", {
            "recipient_name": profile.name if profile else "Arben Dervishi",
            "issuing_institution_name": institution.name,
            "country": institution.country,
            "qualification_title": qualification_title,
            "qualification_category": "Professional",
            "qualification_level": qualification.level,
            "description": qualification.description,
            "competencies": competencies or [],
            "issue_date": date(2026, 1, 1),
            "authorized_signatory": "Dr. Mira Gashi",
        })
        checksum = canonical_checksum(payload)
        credential = Credential.objects.create(
            identifier=f"WIS-TEST-{sequence['value']:03d}",
            recipient_name=profile.name if profile else "Arben Dervishi",
            recipient_profile=profile,
            institution=institution,
            qualification=qualification,
            qualification_title=qualification_title,
            qualification_category="Professional",
            country="XK",
            issue_date=date(2026, 1, 1),
            qualification_level=qualification.level,
            description=qualification.description,
            authorized_signatory="Dr. Mira Gashi",
            registry_status=registry_status,
            canonical_payload=payload,
            checksum=checksum,
        )
        RegistryRecord.objects.create(
            credential=credential,
            tar_id=f"demo:tar:{sequence['value']}",
            checksum=checksum,
            version=1,
            mode="live" if registry_status == "verified" else "demo",
            confirmed=registry_status == "verified",
            payload=payload,
        )
        return credential
    return create


@pytest.fixture
def opportunity_factory():
    def create(**overrides):
        values = {
            "title": "Industrial Electrical Engineer",
            "industry": "Industrial Engineering",
            "jurisdiction": "XK",
            "description": "Maintain safe industrial electrical systems.",
            "minimum_qualification_level": 6,
            "requires_verified_credentials": True,
        }
        values.update(overrides)
        opportunity = Opportunity.objects.create(**values)
        group = RequirementGroup.objects.create(opportunity=opportunity, operator="AND", position=0)
        Requirement.objects.create(
            group=group,
            key="electrical-degree",
            kind="qualification",
            value="BSc Electrical Engineering",
            label="Electrical engineering degree",
            mandatory=True,
        )
        Requirement.objects.create(
            group=group,
            key="safety-certificate",
            kind="qualification",
            value="Industrial Safety Certificate",
            label="Industrial safety certificate",
            mandatory=True,
        )
        return opportunity
    return create

