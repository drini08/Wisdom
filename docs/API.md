# Wisdom REST API

Read endpoints are public in this hackathon prototype. Live issuance and revocation require an issuer key. Responses use JSON except document downloads. Validation errors use `{ "error": { "code", "message", "details" } }`.

## Credentials

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET`, `POST` | `/api/credentials/` | Search/list credentials or issue one. |
| `GET` | `/api/credentials/stats/` | Overview counts. |
| `GET` | `/api/credentials/{identifier}/` | Credential details and lifecycle history. |
| `POST` | `/api/credentials/{identifier}/revoke/` | Application-level revocation. |
| `GET` | `/api/credentials/{identifier}/certificate/` | Download certificate PDF. |
| `GET` | `/api/verify/{identifier}/` | Public multi-source verification. |
| `GET` | `/api/verify/{identifier}/history/` | Read up to 30 latest Registry versions. |

Issuance snapshots recipient, issuer, qualification and competency data, creates an RFC 8785 canonical payload, calculates SHA-256 evidence, then uses the Registry adapter. Live issuance and revocation require `X-Issuer-Key` matching the backend `ISSUER_API_KEY`. Live issuance returns `503` without Registry confirmation rather than creating a locally issued record. Revocation writes a new Registry version before changing local state. `REGISTRY_MODE=demo` is explicitly labelled and never returned as Compellio-verified.

When a demo issuer key has been bootstrapped, newly issued live credentials also include an Ed25519 signature. `GET /api/verify/{identifier}/` returns separate `issuer_key_proof` and `issuer_trust` objects. A `verified` key proof means the signature matches the public key in its Compellio TAR; `issuer_trust: self_asserted` still means no independent institution authority was established. Older or seeded records return `issuer_key_proof: not_provided`.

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

`python backend/manage.py bootstrap_demo_issuer` registers the fictional issuer's public key in a separate TAR. It is idempotent and requires Node.js for key derivation and signature operations. `examples/try-live-demo.ps1 -IssuerKey <local-issuer-access-key>` issues a new signed synthetic sample and prints its verification URL.

