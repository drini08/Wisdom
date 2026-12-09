import hashlib
import json
import secrets
from datetime import timedelta

from django.utils import timezone
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .models import VerificationShare
from .services.portable import compare_file
from .services.registry import RegistryClient, RegistryRejected, RegistryUnavailable
from .views import verify_external_registry_record


def valid_tar(value):
    return isinstance(value, str) and value.startswith("urn:tar:") and len(value) <= 240


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def compare_upload(request):
    tar_id = request.data.get("tar_id", "")
    upload = request.FILES.get("file")
    if not upload or upload.size > 2_000_000:
        return Response({"error": {"message": "Provide a Compellio TAR and a JSON or PDF file under 2 MB."}}, status=400)
    content = upload.read()
    if not tar_id and upload.name.lower().endswith(".json"):
        try:
            document = json.loads(content)
            if isinstance(document, dict):
                tar_id = document.get("compellioTar") or document.get("registry_reference") or ""
        except (ValueError, UnicodeDecodeError):
            pass
    if not valid_tar(tar_id):
        return Response({"error": {"message": "Add a Compellio TAR to the form or the JSON file."}}, status=400)
    try:
        remote = RegistryClient(mode="live").retrieve(tar_id)
        if not remote or remote.get("id") != tar_id:
            return Response({"error": {"message": "The Registry did not return this TAR."}}, status=404)
        comparison = compare_file(upload.name, content, remote)
    except (ValueError, RegistryUnavailable, RegistryRejected) as exc:
        return Response({"error": {"message": str(exc)}}, status=400)
    return Response({"tar_id": tar_id, "comparison": comparison})


@api_view(["POST"])
def create_share(request):
    tar_id = request.data.get("tar_id")
    try:
        days = int(request.data.get("days", 7))
    except (ValueError, TypeError):
        days = 0
    if not valid_tar(tar_id) or not 1 <= days <= 30:
        return Response({"error": {"message": "Provide a Compellio TAR and an expiry of 1 to 30 days."}}, status=400)
    try:
        remote = RegistryClient(mode="live").retrieve(tar_id)
    except (RegistryUnavailable, RegistryRejected) as exc:
        return Response({"error": {"message": str(exc)}}, status=503)
    if not remote or remote.get("id") != tar_id:
        return Response({"error": {"message": "The Registry did not return this TAR."}}, status=404)
    revoke_token = secrets.token_urlsafe(32)
    share = VerificationShare.objects.create(
        token=secrets.token_urlsafe(24),
        revoke_hash=hashlib.sha256(revoke_token.encode()).hexdigest(),
        tar_id=tar_id, expires_at=timezone.now() + timedelta(days=days),
    )
    return Response({"token": share.token, "revoke_token": revoke_token,
                     "expires_at": share.expires_at.isoformat()}, status=201)


@api_view(["GET"])
def read_share(request, token):
    share = VerificationShare.objects.filter(token=token).first()
    if not share or share.revoked_at or share.expires_at <= timezone.now():
        return Response({"error": {"message": "This share link is unavailable or expired."}}, status=410)
    result = verify_external_registry_record(share.tar_id)
    if result.status_code == 200:
        result.data["share_expires_at"] = share.expires_at.isoformat()
    return result


@api_view(["POST"])
def revoke_share(request, token):
    share = VerificationShare.objects.filter(token=token).first()
    supplied = request.data.get("revoke_token", "")
    if not share or not isinstance(supplied, str) or not secrets.compare_digest(
        hashlib.sha256(supplied.encode()).hexdigest(), share.revoke_hash
    ):
        return Response({"error": {"message": "Invalid share management token."}}, status=403)
    share.revoked_at = timezone.now()
    share.save(update_fields=["revoked_at"])
    return Response({"revoked": True})
