# Wisdom REST API

Read endpoints are public in this hackathon prototype. Live issuance and revocation require an issuer key. Responses use JSON except document downloads. Validation errors use `{ "error": { "code", "message", "details" } }`.

Verification accepts a Wisdom credential identifier or a Compellio TAR reference, including a TAR issued by another institution or platform and absent from Wisdom's database. For external records, `credential` is null and `external_record` contains unverified claims extracted from the Registry payload. `registry_authenticity` checks the returned TAR, `document_integrity` checks the Registry payload checksum only, and `registry_lifecycle` reports a status only when both checks pass. An external lookup does not compare the original PDF, verify an issuer signature or identity, or establish diploma validity. Arbitrary credentials on platforms outside the Compellio Registry need a separate adapter and a trusted issuer proof. For Wisdom records, the response separates `registry_authenticity` (the returned TAR matches), `document_integrity` (immutable diploma content and checksum match), `registry_lifecycle` (fresh active/revoked/replaced status), `issuer_key_proof` (demo key signature), and `issuer_trust` (issuer identity assurance). `credential_validity` additionally accounts for expiration. `registry_evidence.reference_match` is true only when Compellio explicitly returns the expected TAR; absent or different IDs never pass. Registry lifecycle remains unconfirmed when the reference or content fails. Each institution has an explicit `is_demo` flag; fictional institutions remain self-asserted even when their Registry evidence and demo signature pass.

Use `GET /api/verify/{tar}/?source=registry` to force a direct Compellio lookup when a local Anvil test chain reuses a TAR also present in Wisdom's database. The verification screen's “Check TAR directly in Compellio” option uses this mode.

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
| `POST` | `/api/verify/compare/upload/` | Compare a JSON or readable PDF upload with a fresh TAR (`multipart`: `file`, optional `tar_id` for JSON with `compellioTar`). |
| `POST` | `/api/shares/` | Create a 1–30 day Registry share link (`tar_id`, `days`); returns a one-time private revoke token. |
| `GET` | `/api/shares/{token}/` | Read fresh Registry evidence while the link is active. |
| `POST` | `/api/shares/{token}/revoke/` | Revoke with `revoke_token`. |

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

