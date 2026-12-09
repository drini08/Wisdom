import uuid

from django.core.validators import MinValueValidator
from django.db import models


class Institution(models.Model):
    TRUST_CHOICES = [
        ("self_asserted", "Self-asserted"),
        ("verified_institution", "Verified institution"),
        ("unknown", "Unknown"),
    ]
    name = models.CharField(max_length=240, unique=True)
    country = models.CharField(max_length=2)
    website = models.URLField(blank=True)
    trust_status = models.CharField(max_length=32, choices=TRUST_CHOICES, default="self_asserted", db_index=True)
    is_demo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class DemoIssuerKey(models.Model):
    institution = models.OneToOneField(Institution, on_delete=models.PROTECT, related_name="demo_issuer_key")
    public_key = models.CharField(max_length=100)
    fingerprint = models.CharField(max_length=64)
    tar_id = models.CharField(max_length=240, unique=True)
    checksum = models.CharField(max_length=70)
    created_at = models.DateTimeField(auto_now_add=True)


class ProfessionalProfile(models.Model):
    profile_key = models.SlugField(unique=True)
    name = models.CharField(max_length=160)
    headline = models.CharField(max_length=240)
    country = models.CharField(max_length=2)
    summary = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Competency(models.Model):
    name = models.CharField(max_length=160, unique=True)
    category = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Qualification(models.Model):
    title = models.CharField(max_length=240)
    institution = models.ForeignKey(Institution, null=True, blank=True, on_delete=models.SET_NULL, related_name="qualifications")
    category = models.CharField(max_length=120)
    level = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)], db_index=True)
    jurisdiction = models.CharField(max_length=12, db_index=True)
    description = models.TextField()
    recognition_status = models.CharField(max_length=120, default="informational")
    professional_fields = models.JSONField(default=list, blank=True)
    competencies = models.ManyToManyField(Competency, related_name="qualifications", blank=True)
    is_demo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["title", "jurisdiction"], name="unique_qualification_jurisdiction")]
        indexes = [models.Index(fields=["category", "level"])]

    def __str__(self):
        return self.title


class QualificationRelationship(models.Model):
    RELATIONSHIP_CHOICES = [
        ("prerequisite", "Prerequisite"),
        ("contains", "Contains"),
        ("related", "Related"),
        ("progresses_to", "Progresses to"),
        ("informational_similarity", "Informational similarity"),
        ("official_equivalence", "Official equivalence"),
    ]
    source = models.ForeignKey(Qualification, on_delete=models.CASCADE, related_name="outgoing_relationships")
    target = models.ForeignKey(Qualification, on_delete=models.CASCADE, related_name="incoming_relationships")
    relationship_type = models.CharField(max_length=40, choices=RELATIONSHIP_CHOICES, db_index=True)
    description = models.TextField(blank=True)
    authoritative = models.BooleanField(default=False)
    evidence_label = models.CharField(max_length=240, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["source", "target", "relationship_type"], name="unique_qualification_relationship")]


class CredentialTemplate(models.Model):
    key = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=240)
    accent_color = models.CharField(max_length=7, default="#301024")
    is_active = models.BooleanField(default=True)


class Credential(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("revoked", "Revoked"),
        ("replaced", "Replaced"),
    ]
    REGISTRY_CHOICES = [
        ("pending", "Pending"),
        ("verified", "Verified"),
        ("demo", "Demonstration evidence"),
        ("unavailable", "Unavailable"),
        ("failed", "Failed"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    identifier = models.CharField(max_length=64, unique=True, db_index=True)
    recipient_name = models.CharField(max_length=160)
    recipient_profile = models.ForeignKey(ProfessionalProfile, null=True, blank=True, on_delete=models.SET_NULL, related_name="credentials")
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="credentials")
    qualification = models.ForeignKey(Qualification, null=True, blank=True, on_delete=models.SET_NULL, related_name="credentials")
    template = models.ForeignKey(CredentialTemplate, null=True, blank=True, on_delete=models.SET_NULL)
    qualification_title = models.CharField(max_length=240)
    qualification_category = models.CharField(max_length=120)
    country = models.CharField(max_length=2)
    issue_date = models.DateField(db_index=True)
    expiration_date = models.DateField(null=True, blank=True, db_index=True)
    qualification_level = models.PositiveSmallIntegerField()
    description = models.TextField()
    competency_snapshot = models.JSONField(default=list)
    authorized_signatory = models.CharField(max_length=160)
    canonical_payload = models.JSONField(default=dict)
    checksum = models.CharField(max_length=70)
    lifecycle_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active", db_index=True)
    registry_status = models.CharField(max_length=20, choices=REGISTRY_CHOICES, default="pending", db_index=True)
    replaced_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient_name", "lifecycle_status"])]

    def __str__(self):
        return self.identifier


class RegistryRecord(models.Model):
    credential = models.OneToOneField(Credential, on_delete=models.CASCADE, related_name="registry_record")
    tar_id = models.CharField(max_length=240, unique=True)
    receipt = models.CharField(max_length=240, blank=True, null=True)
    checksum = models.CharField(max_length=70)
    version = models.PositiveIntegerField(default=1)
    payload = models.JSONField(default=dict)
    mode = models.CharField(max_length=12, choices=[("live", "Live"), ("demo", "Demo")])
    confirmed = models.BooleanField(default=False)
    last_verified_at = models.DateTimeField(null=True, blank=True)
    error_message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class VerificationShare(models.Model):
    token = models.CharField(max_length=64, unique=True)
    revoke_hash = models.CharField(max_length=64)
    tar_id = models.CharField(max_length=240)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class CredentialLifecycleEvent(models.Model):
    credential = models.ForeignKey(Credential, on_delete=models.CASCADE, related_name="lifecycle_events")
    event_type = models.CharField(max_length=40)
    description = models.CharField(max_length=300)
    source = models.CharField(max_length=120, default="Wisdom")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class Opportunity(models.Model):
    title = models.CharField(max_length=240)
    industry = models.CharField(max_length=160, db_index=True)
    jurisdiction = models.CharField(max_length=12, db_index=True)
    description = models.TextField()
    minimum_qualification_level = models.PositiveSmallIntegerField(default=1)
    requires_verified_credentials = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class RequirementGroup(models.Model):
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="requirement_groups")
    operator = models.CharField(max_length=3, choices=[("AND", "All"), ("OR", "Any")], default="AND")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position"]


class Requirement(models.Model):
    KIND_CHOICES = [
        ("qualification", "Specific qualification"),
        ("minimum_level", "Minimum qualification level"),
        ("competency", "Competency"),
        ("recognized_issuer", "Recognized issuer"),
        ("valid_license", "Valid professional licence"),
    ]
    group = models.ForeignKey(RequirementGroup, on_delete=models.CASCADE, related_name="requirements")
    key = models.SlugField(max_length=80)
    kind = models.CharField(max_length=32, choices=KIND_CHOICES)
    value = models.CharField(max_length=240)
    label = models.CharField(max_length=240)
    mandatory = models.BooleanField(default=True)
    rationale = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["group", "key"], name="unique_group_requirement_key")]


class EligibilityAssessment(models.Model):
    profile = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name="assessments")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="assessments")
    status = models.CharField(max_length=32)
    snapshot = models.JSONField(default=dict)
    assessed_at = models.DateTimeField(auto_now_add=True)


class AssessmentResult(models.Model):
    assessment = models.ForeignKey(EligibilityAssessment, on_delete=models.CASCADE, related_name="results")
    requirement = models.ForeignKey(Requirement, on_delete=models.PROTECT)
    satisfied = models.BooleanField()
    evidence = models.JSONField(default=list)
    explanation = models.CharField(max_length=300)


class EvidenceSource(models.Model):
    label = models.CharField(max_length=240)
    url = models.URLField(blank=True)
    source_type = models.CharField(max_length=40, default="authoritative")
    qualification = models.ForeignKey(Qualification, null=True, blank=True, on_delete=models.CASCADE, related_name="evidence_sources")
    opportunity = models.ForeignKey(Opportunity, null=True, blank=True, on_delete=models.CASCADE, related_name="evidence_sources")
    accessed_at = models.DateField(null=True, blank=True)

