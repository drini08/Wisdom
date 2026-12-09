from rest_framework import serializers

from .models import (
    Competency,
    Credential,
    Institution,
    Opportunity,
    ProfessionalProfile,
    Qualification,
    QualificationRelationship,
    Requirement,
    RequirementGroup,
)


class InstitutionSerializer(serializers.ModelSerializer):
    trust_status = serializers.SerializerMethodField()

    def get_trust_status(self, institution):
        return "self_asserted" if institution.is_demo else institution.trust_status

    class Meta:
        model = Institution
        fields = ["id", "name", "country", "website", "trust_status", "is_demo"]


class CompetencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Competency
        fields = ["id", "name", "category", "description"]


class ProfileSerializer(serializers.ModelSerializer):
    credential_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = ProfessionalProfile
        fields = ["id", "profile_key", "name", "headline", "country", "summary", "credential_count"]


class QualificationSerializer(serializers.ModelSerializer):
    institution = InstitutionSerializer(read_only=True)
    competencies = CompetencySerializer(many=True, read_only=True)

    class Meta:
        model = Qualification
        fields = [
            "id", "title", "institution", "category", "level", "jurisdiction",
            "description", "recognition_status", "professional_fields", "competencies", "is_demo",
        ]


class RelationshipSerializer(serializers.ModelSerializer):
    source_title = serializers.CharField(source="source.title", read_only=True)
    target_title = serializers.CharField(source="target.title", read_only=True)

    class Meta:
        model = QualificationRelationship
        fields = ["id", "source", "source_title", "target", "target_title", "relationship_type", "description", "authoritative", "evidence_label"]


class CredentialSerializer(serializers.ModelSerializer):
    institution = InstitutionSerializer(read_only=True)
    qualification = QualificationSerializer(read_only=True)
    registry_reference = serializers.CharField(source="registry_record.tar_id", read_only=True, default=None)
    competencies = serializers.JSONField(source="competency_snapshot", read_only=True)

    class Meta:
        model = Credential
        fields = [
            "id", "identifier", "recipient_name", "recipient_profile", "institution", "qualification",
            "qualification_title", "qualification_category", "country", "issue_date", "expiration_date",
            "qualification_level", "description", "competencies", "authorized_signatory", "checksum",
            "lifecycle_status", "registry_status", "registry_reference", "created_at",
        ]


class CredentialIssueSerializer(serializers.Serializer):
    recipient_name = serializers.CharField(max_length=160)
    recipient_profile = serializers.PrimaryKeyRelatedField(queryset=ProfessionalProfile.objects.all(), allow_null=True, required=False)
    issuing_institution_name = serializers.CharField(max_length=240)
    qualification_title = serializers.CharField(max_length=240)
    qualification_category = serializers.CharField(max_length=120)
    country = serializers.CharField(min_length=2, max_length=2)
    issue_date = serializers.DateField()
    expiration_date = serializers.DateField(allow_null=True, required=False)
    qualification_level = serializers.IntegerField(min_value=1, max_value=8)
    description = serializers.CharField(max_length=2000)
    competencies = serializers.ListField(child=serializers.CharField(max_length=160), min_length=1)
    authorized_signatory = serializers.CharField(max_length=160)
    template_key = serializers.CharField(max_length=40, default="editorial")

    def validate(self, attrs):
        expiration = attrs.get("expiration_date")
        if expiration and expiration <= attrs["issue_date"]:
            raise serializers.ValidationError({"expiration_date": "Expiration must be after the issue date."})
        return attrs


class RequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Requirement
        fields = ["id", "key", "kind", "value", "label", "mandatory", "rationale"]


class RequirementGroupSerializer(serializers.ModelSerializer):
    requirements = RequirementSerializer(many=True)

    class Meta:
        model = RequirementGroup
        fields = ["id", "operator", "position", "requirements"]


class OpportunitySerializer(serializers.ModelSerializer):
    requirement_groups = RequirementGroupSerializer(many=True, read_only=True)

    class Meta:
        model = Opportunity
        fields = ["id", "title", "industry", "jurisdiction", "description", "minimum_qualification_level", "requires_verified_credentials", "is_demo", "requirement_groups"]


class OpportunityCreateSerializer(serializers.ModelSerializer):
    requirements = serializers.ListField(child=serializers.DictField(), write_only=True)

    class Meta:
        model = Opportunity
        fields = ["title", "industry", "jurisdiction", "description", "minimum_qualification_level", "requires_verified_credentials", "requirements"]

    def create(self, validated_data):
        requirements = validated_data.pop("requirements")
        opportunity = Opportunity.objects.create(is_demo=False, **validated_data)
        group = RequirementGroup.objects.create(opportunity=opportunity, operator="AND")
        for position, item in enumerate(requirements):
            Requirement.objects.create(
                group=group,
                key=item.get("key", f"requirement-{position + 1}"),
                kind=item["kind"],
                value=str(item["value"]),
                label=item.get("label", str(item["value"])),
                mandatory=item.get("mandatory", True),
                rationale=item.get("rationale", ""),
            )
        return opportunity

