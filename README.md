# Wisdom

Wisdom is a credential intelligence prototype for the Compellio BlockJump Open Innovation Challenge. It connects verifiable credential infrastructure, qualification intelligence, and deterministic opportunity eligibility in one public experience.

The main flow is now institution issuance → graduate passport → employer verification. The old qualification explorer and fictional opportunity screens are replaced in the frontend; their backend prototype endpoints remain for now.

## Challenge 1 submission

- [Report PDF](submission/Wisdom-BlockJump-Report.pdf) and [editable DOCX](submission/Wisdom-BlockJump-Report.docx), completed on Compellio's official template.
- [Recorded 1:06 demo](https://drive.google.com/file/d/19yYXTt0LxRX954a5oM3TrIJHqOOM4xVT/view?usp=drive_link).
- [Sanitized verification note](submission/Wisdom-BlockJump-Verification-2026-12-13.md).

The recorded interface is included in tested code commit [13311a0](https://github.com/drini08/Wisdom/commit/13311a0b7944e151acfcefba4e9e41d1eca747d5). The demo uses a local Compellio Registry on Anvil and fictional people and institutions. Registry evidence and a demo-key signature do not establish real-world issuer authority, accreditation or holder identity.

## Compellio Registry

For local testing, [registry/compose.yaml](registry/compose.yaml) runs the updated DCAP.Web image and an Anvil test chain. It is based on the official [DCAP.Web compose stack](https://github.com/compellio/DCAP.Web/blob/master/docker-compose.yml). Start Docker Desktop, then run:

```powershell
docker pull ghcr.io/compellio/dcap-web:latest
docker compose -f registry/compose.yaml up -d
```

The reported update fix requires v0.0.8 or later; if you pin the image, use at least v0.0.9 for multi-architecture support. The `latest` image tested here reported v0.0.9. Set `REGISTRY_BASE_URL` to the host and port exposed by your compose stack (the upstream example exposes port 6060; the challenge guide uses port 8080). Set `REGISTRY_MODE=live` and a long random `ISSUER_API_KEY` in the backend environment. Enter the same issuer key in the issuance form. The backend uses `POST /api/v1/TAR` to issue, `PUT /api/v1/TAR/{id}` to revoke, and fresh `GET` calls to verify and read prior versions. It sends canonical JSON bytes for writes because DCAP.Web hashes the submitted bytes.

This is a prototype: the shared issuer key is not institution identity, and the selectable graduate profiles are demonstration data. Before handling real personal records, add issuer accounts, holder authentication and consent, and restrict the public credential listing. The Registry stores submitted JSON off-chain, so do not issue personal data without an appropriate privacy design.

The [trust model](docs/TRUST_MODEL.md) separates Registry integrity, demo issuer signature, issuer authority, accreditation and holder identity. A fictional issuer can demonstrate the first two without a real institution participating.

### Portable verification and sharing

On the verification screen, upload a JSON credential or text-based PDF against its Compellio TAR. JSON is compared as a full Registry payload; Open Badges or VC JSON can include `compellioTar` and `registry_payload` to import an independently issued record. The badge signature format itself is not yet verified. PDFs compare visible recipient, issuer and qualification text only; a matching PDF text result does not prove the PDF bytes, signature, or issuer identity. Scanned PDFs require OCR and are rejected. Files are limited to 2 MB and are processed in memory without storage.

The same screen can create a 1, 7, or 30 day share link. Each visit fetches fresh Compellio evidence. The browser keeps a separate revocation token until the page is closed; save it if you need to revoke the link later. This is a fictional demo flow without holder authentication, so it must not be used to share private real credentials.

### Test a diploma from outside Wisdom

Use a separate local Registry stack so its test records do not mix with the main demo:

```powershell
docker compose -p wisdom-external-test -f registry/compose.yaml -f registry/compose.external-test.yaml up -d
$env:REGISTRY_BASE_URL = 'http://127.0.0.1:8081'
.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8001
```

In a second PowerShell window, start a frontend pointed at that backend:

```powershell
cd frontend
$env:WISDOM_API_PROXY = 'http://127.0.0.1:8001'
npm run dev -- --host 127.0.0.1 --port 5174
```

In a third PowerShell window, run from the repository root:

```powershell
.venv\Scripts\python.exe examples\try-external-registry.py --registry http://127.0.0.1:8081 --wisdom http://127.0.0.1:8001 --frontend http://127.0.0.1:5174
```

The script registers a unique, fictional diploma directly with Compellio, never through Wisdom issuance. It checks that Compellio's GET returns the same record, then confirms Wisdom sees the exact TAR and Registry checksum while leaving issuer identity and diploma validity unconfirmed. Open the printed verification link. The isolated stack can be stopped with `docker compose -p wisdom-external-test -f registry/compose.yaml -f registry/compose.external-test.yaml down` (without `-v`, so its test data remains available).

## Local development

### Backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python backend/manage.py migrate
python backend/manage.py seed_demo
python backend/manage.py runserver
```

For a signed live demonstration, keep the Compellio Registry running, set `REGISTRY_MODE=live`, then run `python backend/manage.py bootstrap_demo_issuer` before issuing a **new** sample credential. The backend uses Node.js for Ed25519 demo signing and verification. The private demo seed stays in ignored `backend/.local/`; only the public key is registered in Compellio. Existing seeded credentials remain unsigned and clearly labelled as demonstration evidence. The issuer's real-world authority remains unconfirmed.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` and the API at `http://localhost:8000/api/`.

API routes and response semantics are documented in [`docs/API.md`](docs/API.md).

## Registry modes

- `REGISTRY_MODE=live` connects to the official Compellio DCAP Registry API configured by `REGISTRY_BASE_URL`.
- `REGISTRY_MODE=demo` creates explicitly labelled local evidence and never reports a Compellio verification. Use it only for isolated demonstration or tests.
- `REGISTRY_MODE=disabled` prevents registry mutations.

Live registrations are serialized because the DCAP Registry does not support parallel registration. Keep blockchain private keys in the Registry service environment, never in Wisdom or this repository.

