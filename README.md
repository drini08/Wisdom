# Wisdom

Wisdom is a credential intelligence prototype for the Compellio BlockJump Open Innovation Challenge. It connects verifiable credential infrastructure, qualification intelligence, and deterministic opportunity eligibility in one public experience.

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
- `REGISTRY_MODE=demo` creates explicitly labelled local evidence and never reports a Compellio verification.
- `REGISTRY_MODE=disabled` prevents registry mutations.

Live registrations are serialized because the DCAP Registry does not support parallel registration. Keep blockchain private keys in the Registry service environment, never in Wisdom or this repository.

