export type Institution = { id: number; name: string; country: string; website: string; trust_status: string; is_demo: boolean }
export type Competency = { id: number; name: string; category: string; description: string }
export type Qualification = {
  id: number; title: string; institution: Institution | null; category: string; level: number;
  jurisdiction: string; description: string; recognition_status: string; professional_fields: string[];
  competencies: Competency[]; is_demo: boolean
}
export type Credential = {
  id: string; identifier: string; recipient_name: string; recipient_profile: number | null;
  institution: Institution; qualification: Qualification | null; qualification_title: string;
  qualification_category: string; country: string; issue_date: string; expiration_date: string | null;
  qualification_level: number; description: string; competencies: string[]; authorized_signatory: string;
  checksum: string; lifecycle_status: string; registry_status: string; registry_reference: string; created_at: string;
  lifecycle_history?: { type: string; description: string; source: string; created_at: string }[]
}
export type Profile = { id: number; profile_key: string; name: string; headline: string; country: string; summary: string; credential_count: number }
export type Requirement = { id: number; key: string; kind: string; value: string; label: string; mandatory: boolean; rationale: string }
export type Opportunity = {
  id: number; title: string; industry: string; jurisdiction: string; description: string;
  minimum_qualification_level: number; requires_verified_credentials: boolean; is_demo: boolean;
  requirement_groups: { id: number; operator: 'AND' | 'OR'; position: number; requirements: Requirement[] }[]
}
export type GraphData = {
  qualifications: Qualification[];
  relationships: { id: number; source: number; source_title: string; target: number; target_title: string; relationship_type: string; description: string; authoritative: boolean; evidence_label: string }[]
}

