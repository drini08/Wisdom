r"""Register a fictional external diploma directly with Compellio, then verify it in Wisdom.

Run from the repository root with the project virtual environment:
    .venv\Scripts\python.exe examples\try-external-registry.py
"""

import argparse
import sys
import time
import uuid
from urllib.parse import quote

import requests
import rfc8785


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="http://127.0.0.1:8080")
    parser.add_argument("--wisdom", default="http://127.0.0.1:8000")
    parser.add_argument("--frontend", default="http://127.0.0.1:5173")
    args = parser.parse_args()

    marker = "EXTERNAL-" + uuid.uuid4().hex[:10].upper()
    payload = {
        "credentialId": marker,
        "demonstration": True,
        "issuer": {"name": "Fictional External Institute"},
        "qualification": {"title": "External Registry Diploma"},
        "recipient": {"name": "Demo Graduate"},
        "status": "active",
        "type": "ExternalDemoDiploma",
    }
    registry = args.registry.rstrip("/")
    wisdom = args.wisdom.rstrip("/")
    response = requests.post(
        f"{registry}/api/v1/TAR",
        data=rfc8785.dumps(payload),
        headers={"Content-Type": "application/json"},
        timeout=15,
    )
    response.raise_for_status()
    issued = response.json()
    tar_id = issued["id"]
    print(f"Fictional external diploma: {marker}", flush=True)
    print(f"Compellio TAR: {tar_id}", flush=True)

    # A successful POST alone is not enough: the public read must return this record.
    retrieved = None
    for attempt in range(5):
        read = requests.get(f"{registry}/api/v1/TAR/{quote(tar_id, safe=':')}", timeout=15)
        read.raise_for_status()
        retrieved = read.json()
        if retrieved.get("data", {}).get("credentialId") == marker:
            break
        if attempt < 4:
            time.sleep(1)
    if retrieved.get("data", {}).get("credentialId") != marker:
        raise RuntimeError(
            "Compellio POST returned a TAR, but GET returned a different record. "
            "This local Registry stack may have stale persisted state; do not treat this run as verified. "
            f"Returned credentialId: {retrieved.get('data', {}).get('credentialId', '<none>')}"
        )

    checked_response = requests.get(
        f"{wisdom}/api/verify/{quote(tar_id, safe='')}/?source=registry", timeout=20
    )
    checked_response.raise_for_status()
    checked = checked_response.json()
    conditions = {
        "external record": checked.get("record_origin") == "external_registry"
        and checked.get("credential") is None,
        "exact TAR": checked.get("registry_evidence", {}).get("reference_match") is True,
        "Registry payload checksum": checked.get("document_integrity", {}).get("status") == "verified",
        "issuer identity stays unconfirmed": checked.get("issuer_trust", {}).get("status") == "unknown",
        "diploma validity stays unconfirmed": checked.get("credential_validity", {}).get("status") == "unable_to_determine",
    }
    for label, passed in conditions.items():
        print(f"{'PASS' if passed else 'FAIL'}: {label}")
    if not all(conditions.values()):
        raise RuntimeError("Wisdom did not return the expected external verification evidence.")
    print(f"Open: {args.frontend.rstrip('/')}/verify/{quote(tar_id, safe='')}?source=registry")


if __name__ == "__main__":
    try:
        main()
    except (requests.RequestException, ValueError, KeyError, RuntimeError) as exc:
        print(f"Live test failed: {exc}", file=sys.stderr)
        sys.exit(1)
