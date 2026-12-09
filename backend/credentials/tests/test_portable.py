import io
import json
from unittest.mock import patch

import pytest
from django.urls import reverse
from reportlab.pdfgen import canvas
from rest_framework.test import APIClient

from credentials.services.registry import canonical_checksum


TAR = "urn:tar:eip155.31337:0xportable"
PAYLOAD = {"type": "OpenBadgeCredential", "recipient": {"name": "Demo Graduate"},
           "issuer": {"name": "Fictional Institute"},
           "qualification": {"title": "Sample Diploma"}, "status": "active"}
REMOTE = {"id": TAR, "data": PAYLOAD, "checksum": canonical_checksum(PAYLOAD), "version": 1}


@pytest.mark.django_db
def test_portable_json_and_pdf_compare_against_fresh_registry():
    client = APIClient()
    badge = {"compellioTar": TAR, "registry_payload": PAYLOAD, "type": "OpenBadgeCredential"}
    from django.core.files.uploadedfile import SimpleUploadedFile
    with patch("credentials.portable_views.RegistryClient.retrieve", return_value=REMOTE):
        checked = client.post(reverse("verify-upload"), {"file": SimpleUploadedFile("badge.json", json.dumps(badge).encode())}, format="multipart")
        changed = client.post(reverse("verify-upload"), {"tar_id": TAR, "file": SimpleUploadedFile("badge.json", json.dumps({**PAYLOAD, "recipient": {"name": "Changed"}}).encode())}, format="multipart")
    assert checked.data["comparison"]["status"] == "match"
    assert changed.data["comparison"]["status"] == "mismatch"

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(50, 700, "Demo Graduate - Fictional Institute - Sample Diploma")
    pdf.save()
    with patch("credentials.portable_views.RegistryClient.retrieve", return_value=REMOTE):
        result = client.post(reverse("verify-upload"), {"tar_id": TAR, "file": SimpleUploadedFile("diploma.pdf", buffer.getvalue())}, format="multipart")
    assert result.data["comparison"]["status"] == "match"
    assert result.data["comparison"]["method"].startswith("Visible text")


@pytest.mark.django_db
def test_share_expires_revokes_and_fetches_registry_each_time():
    client = APIClient()
    with patch("credentials.portable_views.RegistryClient.retrieve", return_value=REMOTE), patch("credentials.views.RegistryClient.retrieve", return_value=REMOTE) as retrieve:
        created = client.post(reverse("share-create"), {"tar_id": TAR, "days": 1}, format="json")
        token = created.data["token"]
        first = client.get(reverse("share-read", args=[token]))
        second = client.get(reverse("share-read", args=[token]))
    assert created.status_code == 201
    assert first.data["registry_authenticity"]["status"] == "verified"
    assert second.data["issuer_trust"]["status"] == "unknown"
    assert retrieve.call_count == 3  # one check at creation, then each view is fresh
    denied = client.post(reverse("share-revoke", args=[token]), {"revoke_token": "wrong"}, format="json")
    assert denied.status_code == 403
    revoked = client.post(reverse("share-revoke", args=[token]), {"revoke_token": created.data["revoke_token"]}, format="json")
    assert revoked.data["revoked"] is True
    assert client.get(reverse("share-read", args=[token])).status_code == 410
