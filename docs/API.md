# Wisdom REST API

All endpoints are public in this hackathon prototype. Responses use JSON except document downloads. Validation errors use `{ "error": { "code", "message", "details" } }`.

## Credentials

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET`, `POST` | `/api/credentials/` | Search/list credentials or issue one. |
| `GET` | `/api/credentials/stats/` | Overview counts. |
| `GET` | `/api/credentials/{identifier}/` | Credential details and lifecycle history. |
| `POST` | `/api/credentials/{identifier}/revoke/` | Application-level revocation. |
| `GET` | `/api/credentials/{identifier}/certificate/` | Download certificate PDF. |
| `GET` | `/api/verify/{identifier}/` | Public multi-source verification. |

Issuance snapshots recipient, issuer, qualification and competency data, creates an RFC 8785 canonical payload, calculates SHA-256 evidence, then uses the Registry adapter. `REGISTRY_MODE=demo` is explicitly labelled and never returned as Compellio-verified.

## Intelligence

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/qualifications/` | Qualification catalogue. |
| `GET` | `/api/qualifications/graph/` | Qualifications and relationship edges. |
| `GET` | `/api/qualifications/compare/?first={id}&second={id}` | Informational comparison. |
| `POST` | `/api/qualifications/{id}/explain/` | Validated, clearly labelled Gemini interpretation. |

AI output cannot establish authenticity, accreditation, official recognition, or legal equivalence. The endpoint returns `503` when Gemini is not configured.

## Opportunities and eligibility

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET`, `POST` | `/api/opportunities/` | Catalogue or create a custom requirement profile. |
| `POST` | `/api/eligibility/evaluate/` | Deterministic profile assessment. |
| `GET` | `/api/eligibility/assessments/{id}/report/` | Download assessment PDF. |

Evaluation accepts `profile_id` and `opportunity_id`. Missing mandatory requirements always prevent a `met` result.

## Demonstration data

`python backend/manage.py seed_demo` creates fictional profiles, qualifications, relationships and opportunities. Seeded credential evidence is always marked as demonstration evidence. Run the Compellio DCAP Registry separately and set `REGISTRY_MODE=live` to demonstrate confirmed TAR registration.

