# Wisdom trust model

Wisdom proves that a credential record was registered in the Compellio Registry, has not changed without detection, and has a readable version history. New demonstration credentials can also carry an Ed25519 signature from a locally controlled demo issuer key. Its public key is registered in a separate Compellio TAR. These checks prove record integrity and continuity with that demo key. They do **not** prove that a real institution created the record, was authorized to issue the qualification, or verified the recipient's identity. Fictional demonstration institutions remain labelled as self-asserted.

## Evidence the verifier should see

| Question | Required proof | Current state |
| --- | --- | --- |
| Is this the registered record? | Recompute the payload checksum and compare it with the latest Compellio TAR; show its chain, contract ID, version and status. | Working locally. |
| Which demo key signed this record? | Verify the Ed25519 signature using the public key in a separate Compellio TAR, and check that TAR's checksum, issuer label and fingerprint. | Working for newly issued signed demo credentials. The private key is held locally. |
| Who controls the named institution? | A dated, independent binding of the key to a real institution (for example, a domain challenge and an authorized administrator). | Unconfirmed. A demo signature is not institution identity proof. |
| Was this institution allowed to award this qualification? | A current, primary-source authority record matching the institution, programme or licence, jurisdiction and issue date. Show the source URL, scope, review date and expiry. | Missing. A database flag or AI answer is insufficient. |
| Is the named holder the intended recipient? | An institution-controlled identity check and a private, consent-based sharing flow. | Missing. Demonstration names are fictional. |
| Is the credential still valid? | Read the latest Registry version, including revocation or replacement, and check expiration. | Working locally. |

The verifier should report these as separate checks. A passing checksum must never turn a missing issuer or holder check into a green result.

## Demo setup without a participating institution

1. Run `python backend/manage.py seed_demo` to create the fictional issuer and synthetic records.
2. With the live Compellio Registry running, run `python backend/manage.py migrate` and `python backend/manage.py bootstrap_demo_issuer`. The command stores a private seed in ignored `backend/.local/` and registers only its public key, fingerprint and self-asserted status in Compellio. Back up the private file securely if you need to issue more records later.
3. Issue a **new** credential using the existing issuance API or `examples/try-live-demo.ps1`. Existing records predate the key and correctly show `not_provided` for the signature check.
4. Share its verification URL. The verifier fetches the latest credential TAR and issuer-key TAR, recomputes both checksums and verifies the signature. Change any signed field or either Registry record and the proof fails. A later revocation updates the credential TAR status; the original signature remains valid over the original fields, while lifecycle shows revoked.

The backend needs Node.js for Ed25519 because this Windows environment blocks the Python cryptography package. The Node process receives the private seed on stdin, never as a command argument. This is a demo key controlled by the project team, not a credential from a real institution.

## Production trust steps

1. Give each real institution its own signing key and administrator account. Require proof of domain control before that key can be bound to an institution. Log key rotation and revocation.
2. Store a scoped issuer evidence record with the exact primary source, programme or licence, dates, reviewer and result. Keep a digest and its Compellio TAR reference so later changes are visible. For Kosovo academic programmes, the [Kosovo Accreditation Agency](https://akreditimi.rks-gov.net/) is a relevant primary source; other jurisdictions need their own authorities.
3. Include the issuer key ID and evidence reference in every signed credential payload sent to Compellio. Verify the signature, evidence scope, expiry, latest TAR and credential lifecycle at check time.
4. Add holder consent and access controls before real personal credentials are issued. The current public credential list is for synthetic demonstration data only.

No participating institution is needed to demonstrate Registry anchoring, signed records, verification and revocation in this challenge. An actual institution or authorized test issuer would be needed only before Wisdom can honestly show a positive **real-world issuer authority** result. A fictional issuer cannot become independently verified by assigning a database status.

## Google AI Studio and Gemini

The [challenge brief](https://kutia.net/wp-content/uploads/2026/11/BlockJump_Challenge_1_-_Certifications_v1.2.pdf) permits AI tools for the interface and requires a working Compellio Registry API integration. Wisdom already has an optional server-side Gemini endpoint for informational qualification explanations. A useful next Gemini feature is **evidence preparation**: extract an institution name, programme, decision date and quoted source location from a public authority document for human review. The reviewer must inspect the source and make the trust decision. AI output is never issuer authorization or accreditation proof.

Keep the Gemini API key on the server. Use public or synthetic source material while experimenting: Google's [Gemini API pricing page](https://ai.google.dev/gemini-api/docs/pricing) says free-tier content may be used to improve its products, while standard paid-tier content is not. Do not send private diploma or identity data to the free tier.
