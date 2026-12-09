"""Compare portable files with a fresh Compellio record without endorsing their claims."""

import io
import json

from pypdf import PdfReader

from .registry import canonical_checksum


def claimed(value):
    if isinstance(value, dict):
        value = value.get("name")
    return value.strip() if isinstance(value, str) else None


def compare_file(filename, content, remote):
    data = remote.get("data")
    if not isinstance(data, dict):
        raise ValueError("The Registry record has no comparable JSON payload.")
    expected_checksum = remote.get("checksum")
    integrity = isinstance(expected_checksum, str) and canonical_checksum(data).casefold() == expected_checksum.casefold()
    if filename.lower().endswith(".json"):
        try:
            document = json.loads(content)
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("Upload a valid JSON credential file.") from exc
        if not isinstance(document, dict):
            raise ValueError("The JSON credential must be an object.")
        supplied = document.get("registry_payload", document)
        if not isinstance(supplied, dict):
            raise ValueError("registry_payload must be a JSON object.")
        if supplied is document:
            supplied = {key: value for key, value in document.items() if key not in ("compellioTar", "registry_reference")}
        match = canonical_checksum(supplied) == canonical_checksum(data)
        kind = "Open Badges / VC JSON" if "OpenBadgeCredential" in str(document.get("type", "")) else "JSON credential"
        method = "Full JSON payload comparison"
    elif filename.lower().endswith(".pdf"):
        try:
            text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages[:10])
        except Exception as exc:
            raise ValueError("This PDF could not be read. Scanned PDFs need OCR before comparison.") from exc
        fields = {
            "recipient": claimed(data.get("recipient")),
            "issuer": claimed(data.get("issuer")),
            "qualification": claimed(data.get("qualification", {}).get("title")) if isinstance(data.get("qualification"), dict) else None,
        }
        checked = {key: bool(value and value.casefold() in text.casefold()) for key, value in fields.items() if value}
        if not checked:
            raise ValueError("The Registry record has no readable diploma fields to compare.")
        match = all(checked.values())
        kind = "PDF"
        method = "Visible text comparison; PDF bytes and signature are not authenticated"
    else:
        raise ValueError("Upload a .json or .pdf credential file.")
    return {"file_type": kind, "method": method, "registry_checksum_valid": integrity,
            "status": "match" if integrity and match else "mismatch" if integrity else "unconfirmed",
            "fields": checked if filename.lower().endswith(".pdf") else None}
