"""Demo issuer signatures. A signature proves key continuity, not institutional authority."""

import base64
import hashlib
import json
import os
import secrets
import subprocess
from pathlib import Path

import rfc8785
from django.conf import settings

from credentials.models import DemoIssuerKey
from credentials.services.registry import RegistryClient, RegistryRejected, RegistryUnavailable, canonical_checksum


PROOF_TYPE = "WisdomDemoEd25519V1"


def _private_key_path(institution_id):
    return settings.DEMO_ISSUER_KEY_DIR / f"issuer-{institution_id}.key"


def _public_bytes(private_key):
    result = _node_crypto("public", seed=base64.b64encode(private_key).decode("ascii"))
    return base64.b64decode(result["publicKey"], validate=True)


def _node_crypto(action, **values):
    try:
        completed = subprocess.run(
            [settings.NODE_BINARY, str(Path(__file__).with_name("ed25519.js"))],
            input=json.dumps({"action": action, **values}), text=True, capture_output=True,
            timeout=10, check=True,
        )
        return json.loads(completed.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise RegistryRejected("The demo issuer signature service is unavailable.") from exc


def bootstrap_demo_key(institution, registry_client=None):
    """Create one local key and anchor its public half in a live Registry TAR."""
    if not institution.is_demo:
        raise RegistryRejected("Demo issuer keys require a fictional demonstration institution.")
    registry_client = registry_client or RegistryClient(mode="live")
    if registry_client.mode != "live":
        raise RegistryRejected("Demo issuer keys require the live Compellio Registry.")
    path = _private_key_path(institution.id)
    existing = DemoIssuerKey.objects.filter(institution=institution).first()
    if existing:
        if not path.exists():
            raise RegistryRejected("The registered demo issuer private key is missing.")
        private = path.read_bytes()
        if base64.b64encode(_public_bytes(private)).decode("ascii") != existing.public_key:
            raise RegistryRejected("The local issuer key differs from its registered public key.")
        return existing
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        # A previous Registry request may have failed after the key was created.
        private = path.read_bytes()
    else:
        private = secrets.token_bytes(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as file:
            file.write(private)
    public = _public_bytes(private)
    fingerprint = hashlib.sha256(public).hexdigest()
    profile = {
        "@context": "https://wisdom.credentials.example/context/issuer-key/v1",
        "type": "WisdomDemoIssuerKey",
        "issuer": {"name": institution.name, "country": institution.country},
        "publicKey": base64.b64encode(public).decode("ascii"),
        "fingerprint": fingerprint,
        "authority": "self_asserted",
        "purpose": "demonstration_only",
        "status": "active",
    }
    remote = registry_client.register(profile)
    checksum = canonical_checksum(profile)
    if not isinstance(remote, dict):
        raise RegistryRejected("The issuer key Registry response was invalid.")
    if (remote.get("confirmed") is not True or not isinstance(remote.get("checksum"), str)
            or remote["checksum"].casefold() != checksum.casefold()
            or not isinstance(remote.get("id"), str) or not remote["id"].strip()
            or remote.get("data") != profile):
        raise RegistryRejected("The issuer key Registry checksum did not match.")
    return DemoIssuerKey.objects.create(
        institution=institution, public_key=profile["publicKey"], fingerprint=fingerprint,
        tar_id=remote["id"], checksum=checksum,
    )


def attach_demo_signature(payload, institution):
    if not institution.is_demo:
        return payload
    key = DemoIssuerKey.objects.filter(institution=institution).first()
    if not key:
        return payload
    path = _private_key_path(institution.id)
    if not path.exists():
        raise RegistryRejected("The demo issuer private key is missing.")
    private = path.read_bytes()
    if base64.b64encode(_public_bytes(private)).decode("ascii") != key.public_key:
        raise RegistryRejected("The demo issuer private key does not match its Registry binding.")
    signature = _node_crypto("sign", seed=base64.b64encode(private).decode("ascii"), data=base64.b64encode(rfc8785.dumps(payload)).decode("ascii"))["signature"]
    return {**payload, "proof": {
        "type": PROOF_TYPE,
        "issuerKeyTarId": key.tar_id,
        "publicKeyFingerprint": key.fingerprint,
        "signature": signature,
    }}


def verify_demo_signature(payload, institution, registry_client=None):
    proof = payload.get("proof")
    if not proof:
        return {"status": "not_provided", "source": "No issuer signature"}
    result = {"status": "mismatch", "source": "Compellio Registry + Ed25519"}
    if not isinstance(proof, dict) or proof.get("type") != PROOF_TYPE:
        return result
    key = DemoIssuerKey.objects.filter(institution=institution, tar_id=proof.get("issuerKeyTarId")).first()
    if not key or key.fingerprint != proof.get("publicKeyFingerprint"):
        return result
    try:
        remote = (registry_client or RegistryClient(mode="live")).retrieve(key.tar_id)
    except (RegistryUnavailable, RegistryRejected):
        return {"status": "unavailable", "source": "Compellio Registry + Ed25519"}
    if not isinstance(remote, dict) or remote.get("id") != key.tar_id:
        return result
    profile = remote.get("data")
    if not isinstance(profile, dict) or not isinstance(remote.get("checksum"), str):
        return result
    try:
        profile_checksum = canonical_checksum(profile)
    except (TypeError, ValueError, OverflowError):
        return result
    if (not profile or remote["checksum"].casefold() != profile_checksum.casefold()
            or remote.get("checksum", "").casefold() != key.checksum.casefold()
            or profile.get("publicKey") != key.public_key
            or profile.get("fingerprint") != key.fingerprint
            or profile.get("issuer") != payload.get("issuer")
            or profile.get("authority") != "self_asserted"
            or profile.get("purpose") != "demonstration_only"
            or profile.get("status") != "active"):
        return result
    try:
        public_bytes = base64.b64decode(key.public_key, validate=True)
        signature = base64.b64decode(proof["signature"], validate=True)
        if hashlib.sha256(public_bytes).hexdigest() != key.fingerprint:
            return result
        signed_payload = {name: value for name, value in payload.items() if name not in ("proof", "status")}
        valid = _node_crypto(
            "verify", publicKey=key.public_key,
            signature=base64.b64encode(signature).decode("ascii"),
            data=base64.b64encode(rfc8785.dumps(signed_payload)).decode("ascii"),
        )["valid"]
        if not valid:
            return result
    except (RegistryRejected, ValueError, KeyError, TypeError):
        return result
    return {**result, "status": "verified", "tar_id": key.tar_id, "fingerprint": key.fingerprint}
