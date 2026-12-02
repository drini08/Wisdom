import hashlib
import threading
import uuid

import requests
import rfc8785
from django.conf import settings

_registration_lock = threading.Lock()


class RegistryUnavailable(RuntimeError):
    pass


class RegistryRejected(RuntimeError):
    pass


def canonical_checksum(payload: dict) -> str:
    canonical = rfc8785.dumps(payload)
    return "0x" + hashlib.sha256(canonical).hexdigest()


def verification_result(
    *,
    expected_checksum: str,
    registry_checksum: str | None,
    registry_available: bool,
    lifecycle_status: str,
    issuer_trust: str,
) -> dict:
    registry_status = "unavailable"
    integrity_status = "unable_to_determine"
    if registry_available:
        registry_status = "verified" if registry_checksum else "not_found"
        if registry_checksum:
            integrity_status = (
                "verified"
                if registry_checksum.casefold() == expected_checksum.casefold()
                else "mismatch"
            )
    return {
        "registry_authenticity": {
            "status": registry_status,
            "source": "Compellio Registry",
        },
        "document_integrity": {
            "status": integrity_status,
            "source": "Wisdom checksum comparison",
        },
        "credential_validity": {
            "status": lifecycle_status,
            "source": "Wisdom application database",
        },
        "issuer_trust": {
            "status": issuer_trust,
            "source": "Wisdom application database",
        },
    }


class RegistryClient:
    def __init__(self, base_url=None, timeout=None, mode=None):
        self.base_url = (base_url or settings.REGISTRY_BASE_URL).rstrip("/")
        self.timeout = timeout or settings.REGISTRY_TIMEOUT_SECONDS
        self.mode = mode or settings.REGISTRY_MODE

    @property
    def endpoint(self):
        return f"{self.base_url}/api/v1/TAR"

    def register(self, payload: dict) -> dict:
        if self.mode == "disabled":
            raise RegistryUnavailable("Registry mutations are disabled.")
        if self.mode == "demo":
            return {
                "id": f"demo:tar:{uuid.uuid4()}",
                "receipt": None,
                "data": payload,
                "checksum": canonical_checksum(payload),
                "version": 1,
                "mode": "demo",
                "confirmed": False,
            }
        try:
            with _registration_lock:
                # DCAP.Web hashes the submitted JSON bytes; send the bytes Wisdom checks.
                response = requests.post(
                    self.endpoint,
                    data=rfc8785.dumps(payload),
                    headers={"Content-Type": "application/json"},
                    timeout=self.timeout,
                )
        except requests.RequestException as exc:
            raise RegistryUnavailable("Compellio Registry is currently unavailable.") from exc
        if response.status_code != 201:
            raise RegistryRejected(f"Compellio Registry rejected the record ({response.status_code}).")
        data = response.json()
        return {**data, "mode": "live", "confirmed": True}

    def update(self, tar_id: str, payload: dict) -> dict:
        if self.mode != "live":
            raise RegistryUnavailable("Live Registry updates are not configured.")
        try:
            with _registration_lock:
                response = requests.put(
                    f"{self.endpoint}/{tar_id}",
                    data=rfc8785.dumps(payload),
                    headers={"Content-Type": "application/json"},
                    timeout=self.timeout,
                )
        except requests.RequestException as exc:
            raise RegistryUnavailable("Compellio Registry is currently unavailable.") from exc
        if response.status_code not in (200, 201):
            raise RegistryRejected(f"Compellio Registry rejected the update ({response.status_code}).")
        return response.json()

    def retrieve(self, tar_id: str) -> dict:
        if self.mode != "live":
            raise RegistryUnavailable("Live Registry retrieval is not configured.")
        try:
            response = requests.get(f"{self.endpoint}/{tar_id}", timeout=self.timeout)
        except requests.RequestException as exc:
            raise RegistryUnavailable("Compellio Registry is currently unavailable.") from exc
        if response.status_code == 404:
            return {}
        if response.status_code != 200:
            raise RegistryRejected(f"Compellio Registry returned {response.status_code}.")
        return response.json()

    def retrieve_version(self, tar_id: str, version: int) -> dict:
        if self.mode != "live":
            raise RegistryUnavailable("Live Registry retrieval is not configured.")
        try:
            response = requests.get(f"{self.endpoint}/version/{tar_id}:{version}", timeout=self.timeout)
        except requests.RequestException as exc:
            raise RegistryUnavailable("Compellio Registry is currently unavailable.") from exc
        if response.status_code != 200:
            raise RegistryRejected(f"Compellio Registry returned {response.status_code}.")
        return response.json()

