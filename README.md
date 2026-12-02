# Wisdom

Wisdom is a credential intelligence prototype for the Compellio BlockJump Open Innovation Challenge. It connects verifiable credential infrastructure, qualification intelligence, and deterministic opportunity eligibility in one public experience.

The main flow is now institution issuance → graduate passport → employer verification. The old qualification explorer and fictional opportunity screens are replaced in the frontend; their backend prototype endpoints remain for now.

## Compellio Registry

For local testing, [registry/compose.yaml](registry/compose.yaml) runs the updated DCAP.Web image and an Anvil test chain. It is based on the official [DCAP.Web compose stack](https://github.com/compellio/DCAP.Web/blob/master/docker-compose.yml). Start Docker Desktop, then run:

```powershell
docker pull ghcr.io/compellio/dcap-web:latest
docker compose -f registry/compose.yaml up -d
```

The reported update fix requires v0.0.8 or later; if you pin the image, use at least v0.0.9 for multi-architecture support. The `latest` image tested here reported v0.0.9. Set `REGISTRY_BASE_URL` to the host and port exposed by your compose stack (the upstream example exposes port 6060; the challenge guide uses port 8080). Set `REGISTRY_MODE=live` and a long random `ISSUER_API_KEY` in the backend environment. Enter the same issuer key in the issuance form. The backend uses `POST /api/v1/TAR` to issue, `PUT /api/v1/TAR/{id}` to revoke, and fresh `GET` calls to verify and read prior versions. It sends canonical JSON bytes for writes because DCAP.Web hashes the submitted bytes.

This is a prototype: the shared issuer key is not institution identity, and the selectable graduate profiles are demonstration data. Before handling real personal records, add issuer accounts, holder authentication and consent, and restrict the public credential listing. The Registry stores submitted JSON off-chain, so do not issue personal data without an appropriate privacy design.

The [trust model](docs/TRUST_MODEL.md) separates Registry integrity, demo issuer signature, issuer authority, accreditation and holder identity. A fictional issuer can demonstrate the first two without a real institution participating.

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

