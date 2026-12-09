from datetime import date, timedelta

from django.core.management.base import BaseCommand

from credentials.models import (
    Competency,
    Credential,
    CredentialLifecycleEvent,
    CredentialTemplate,
    Institution,
    Opportunity,
    ProfessionalProfile,
    Qualification,
    QualificationRelationship,
    RegistryRecord,
    Requirement,
    RequirementGroup,
)
from credentials.services.issuance import build_payload
from credentials.services.registry import canonical_checksum


class Command(BaseCommand):
    help = "Create the fictional Wisdom hackathon demonstration dataset."

    def handle(self, *args, **options):
        templates = [
            ("editorial", "Editorial", "A restrained typographic certificate."),
            ("architectural", "Architectural", "A geometric certificate inspired by the Wisdom arc."),
            ("classic", "Classic", "A minimal institutional certificate."),
            ("folio", "Folio", "A warm paper certificate with an editorial spine."),
            ("nocturne", "Nocturne", "A dark framed certificate with rose accents."),
        ]
        for key, name, description in templates:
            CredentialTemplate.objects.update_or_create(key=key, defaults={"name": name, "description": description})

        kei, _ = Institution.objects.update_or_create(
            name="Kosovo Engineering Institute",
            defaults={"country": "XK", "trust_status": "self_asserted", "is_demo": True, "website": "https://example.org/kei"},
        )
        academy, _ = Institution.objects.update_or_create(
            name="European Technology Academy",
            defaults={"country": "DE", "trust_status": "self_asserted", "is_demo": True, "website": "https://example.org/eta"},
        )
        project_org, _ = Institution.objects.update_or_create(
            name="Project Practice Institute",
            defaults={"country": "GB", "trust_status": "self_asserted", "is_demo": True},
        )

        competency_names = {
            "Circuit Analysis": "Electrical Engineering",
            "Power Distribution": "Electrical Engineering",
            "Electrical Systems": "Electrical Engineering",
            "CAD": "Engineering Tools",
            "Hazard Control": "Occupational Safety",
            "Machinery Safety": "Occupational Safety",
            "Python": "Software Engineering",
            "Software Architecture": "Software Engineering",
            "Network Security": "Cybersecurity",
            "Threat Analysis": "Cybersecurity",
            "Risk Management": "Project Management",
            "Project Planning": "Project Management",
        }
        competencies = {
            name: Competency.objects.update_or_create(name=name, defaults={"category": category})[0]
            for name, category in competency_names.items()
        }

        qualifications_data = [
            ("BSc Electrical Engineering", kei, "Academic", 6, "XK", ["Circuit Analysis", "Power Distribution", "Electrical Systems", "CAD"], ["Electrical Engineering", "Industrial Engineering"]),
            ("Industrial Safety Certificate", kei, "Professional", 5, "XK", ["Hazard Control", "Machinery Safety"], ["Industrial Engineering", "Construction"]),
            ("BSc Software Engineering", academy, "Academic", 6, "DE", ["Python", "Software Architecture"], ["Software Engineering"]),
            ("Cybersecurity Analyst Certificate", academy, "Professional", 5, "EU", ["Network Security", "Threat Analysis"], ["Cybersecurity"]),
            ("Project Management Professional", project_org, "Professional", 6, "GLOBAL", ["Risk Management", "Project Planning"], ["Project Management"]),
            ("MSc Engineering Admission", academy, "Academic pathway", 7, "EU", ["Research Methods"], ["Academic Education"]),
        ]
        qualifications = {}
        for title, institution, category, level, jurisdiction, skills, fields in qualifications_data:
            qualification, _ = Qualification.objects.update_or_create(
                title=title,
                jurisdiction=jurisdiction,
                defaults={
                    "institution": institution,
                    "category": category,
                    "level": level,
                    "description": f"Demonstration qualification covering {', '.join(skills)}.",
                    "recognition_status": "demo_catalogue",
                    "professional_fields": fields,
                    "is_demo": True,
                },
            )
            for skill in skills:
                competency, _ = Competency.objects.get_or_create(name=skill)
                qualification.competencies.add(competency)
            qualifications[title] = qualification

        QualificationRelationship.objects.update_or_create(
            source=qualifications["BSc Electrical Engineering"],
            target=qualifications["Industrial Safety Certificate"],
            relationship_type="related",
            defaults={"description": "Safety certification complements work in industrial electrical environments.", "authoritative": False, "evidence_label": "Wisdom demonstration relationship"},
        )
        QualificationRelationship.objects.update_or_create(
            source=qualifications["BSc Electrical Engineering"],
            target=qualifications["MSc Engineering Admission"],
            relationship_type="progresses_to",
            defaults={"description": "A typical academic progression pathway; admission rules vary by institution.", "authoritative": False, "evidence_label": "Informational pathway"},
        )

        profiles_data = [
            ("elira", "Elira Kelmendi", "Software engineering graduate", "XK", "Early-career engineer with an academic software foundation."),
            ("arben", "Arben Dervishi", "Electrical engineer", "XK", "Electrical engineer preparing for industrial systems work."),
            ("lina", "Lina Petrovic", "Construction operations professional", "DE", "Site operations professional with project and safety experience."),
        ]
        profiles = {}
        for key, name, headline, country, summary in profiles_data:
            profiles[key], _ = ProfessionalProfile.objects.update_or_create(
                profile_key=key,
                defaults={"name": name, "headline": headline, "country": country, "summary": summary},
            )

        self._credential(
            "WIS-DEMO-ELECTRICAL",
            profiles["arben"],
            kei,
            qualifications["BSc Electrical Engineering"],
            ["Circuit Analysis", "Power Distribution", "Electrical Systems", "CAD"],
            "demo",
        )
        self._credential(
            "WIS-DEMO-SOFTWARE",
            profiles["elira"],
            academy,
            qualifications["BSc Software Engineering"],
            ["Python", "Software Architecture"],
            "demo",
        )
        expired = self._credential(
            "WIS-DEMO-PROJECT",
            profiles["lina"],
            project_org,
            qualifications["Project Management Professional"],
            ["Risk Management", "Project Planning"],
            "demo",
            expiration=date.today() - timedelta(days=30),
        )

        opportunities = [
            ("Industrial Electrical Engineer", "Industrial Engineering", "XK", "Operate and maintain electrical systems in regulated industrial environments.", 6, [
                ("electrical-degree", "qualification", "BSc Electrical Engineering", "Electrical engineering degree", True),
                ("safety-certificate", "qualification", "Industrial Safety Certificate", "Industrial safety certificate", True),
                ("power-distribution", "competency", "Power Distribution", "Power distribution competency", False),
            ]),
            ("Software Engineer", "Technology", "EU", "Build reliable software systems for digital products.", 6, [
                ("software-degree", "qualification", "BSc Software Engineering", "Software engineering degree", True),
                ("python", "competency", "Python", "Python programming", False),
            ]),
            ("Cybersecurity Analyst", "Cybersecurity", "EU", "Monitor, investigate, and communicate security threats.", 5, [
                ("cyber-certificate", "qualification", "Cybersecurity Analyst Certificate", "Cybersecurity certificate", True),
                ("threat-analysis", "competency", "Threat Analysis", "Threat analysis", True),
            ]),
            ("Construction Site Supervisor", "Construction", "DE", "Coordinate safe execution of work on active sites.", 5, [
                ("safety", "qualification", "Industrial Safety Certificate", "Industrial safety certificate", True),
                ("risk", "competency", "Risk Management", "Risk management", False),
            ]),
            ("Project Manager", "Professional Services", "GLOBAL", "Lead delivery against scope, schedule, and risk.", 6, [
                ("pmp", "qualification", "Project Management Professional", "Project management qualification", True),
            ]),
            ("Master's Degree Admission", "Academic Education", "EU", "Demonstration postgraduate engineering admission profile.", 6, [
                ("bachelor", "minimum_level", "6", "Bachelor-level qualification", True),
            ]),
        ]
        for title, industry, jurisdiction, description, level, requirements in opportunities:
            opportunity, _ = Opportunity.objects.update_or_create(
                title=title,
                jurisdiction=jurisdiction,
                defaults={"industry": industry, "description": description, "minimum_qualification_level": level, "requires_verified_credentials": True, "is_demo": True},
            )
            opportunity.requirement_groups.all().delete()
            group = RequirementGroup.objects.create(opportunity=opportunity, operator="AND")
            for key, kind, value, label, mandatory in requirements:
                Requirement.objects.create(group=group, key=key, kind=kind, value=value, label=label, mandatory=mandatory)

        self.stdout.write(self.style.SUCCESS("Wisdom demonstration data is ready."))

    def _credential(self, identifier, profile, institution, qualification, skills, registry_status, expiration=None):
        values = {
            "recipient_name": profile.name,
            "issuing_institution_name": institution.name,
            "qualification_title": qualification.title,
            "qualification_category": qualification.category,
            "country": institution.country,
            "issue_date": date(2025, 6, 12),
            "expiration_date": expiration,
            "qualification_level": qualification.level,
            "description": qualification.description,
            "competencies": skills,
            "authorized_signatory": "Dr. Mira Gashi",
        }
        payload = build_payload(identifier, values)
        checksum = canonical_checksum(payload)
        credential, created = Credential.objects.update_or_create(
            identifier=identifier,
            defaults={
                "recipient_name": profile.name,
                "recipient_profile": profile,
                "institution": institution,
                "qualification": qualification,
                "template": CredentialTemplate.objects.filter(key="editorial").first(),
                "qualification_title": qualification.title,
                "qualification_category": qualification.category,
                "country": institution.country,
                "issue_date": values["issue_date"],
                "expiration_date": expiration,
                "qualification_level": qualification.level,
                "description": qualification.description,
                "competency_snapshot": skills,
                "authorized_signatory": values["authorized_signatory"],
                "canonical_payload": payload,
                "checksum": checksum,
                "lifecycle_status": "active",
                "registry_status": registry_status,
            },
        )
        RegistryRecord.objects.update_or_create(
            credential=credential,
            defaults={
                "tar_id": f"{'urn:tar:eip155.31337' if registry_status == 'verified' else 'demo:tar'}:{identifier.lower()}",
                "receipt": f"demo-{identifier.lower()}",
                "checksum": checksum,
                "version": 1,
                "payload": payload,
                "mode": "live" if registry_status == "verified" else "demo",
                "confirmed": registry_status == "verified",
            },
        )
        if created:
            CredentialLifecycleEvent.objects.create(credential=credential, event_type="issued", description="Seeded fictional demonstration credential.", source="Wisdom demo dataset")
        return credential

