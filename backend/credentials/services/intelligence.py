import json
import re

from django.conf import settings

AUTHORITATIVE_CLAIMS = re.compile(
    r"\b(officially equivalent|legally equivalent|accredited issuer|proves authenticity|officially recognized)\b",
    re.IGNORECASE,
)


def validate_ai_intelligence(payload: dict) -> dict:
    required = {"summary", "relationship_explanations", "suggested_pathways"}
    if not required.issubset(payload):
        raise ValueError("AI response is missing required fields.")
    combined = " ".join([
        str(payload["summary"]),
        *[str(item) for item in payload["relationship_explanations"]],
        *[str(item) for item in payload["suggested_pathways"]],
    ])
    if AUTHORITATIVE_CLAIMS.search(combined):
        raise ValueError("AI output attempted to make an authoritative recognition claim.")
    return {
        "summary": str(payload["summary"])[:1200],
        "relationship_explanations": [str(item)[:500] for item in payload["relationship_explanations"][:6]],
        "suggested_pathways": [str(item)[:300] for item in payload["suggested_pathways"][:6]],
        "authoritative": False,
        "disclaimer": "AI-generated interpretation does not establish authenticity, accreditation, official recognition, or legal equivalence.",
    }


def generate_qualification_intelligence(qualification) -> dict:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("Gemini intelligence is not configured.")
    from google import genai

    competency_names = [item.name for item in qualification.competencies.all()]
    prompt = f"""Explain this qualification for a credential intelligence prototype.
Qualification: {qualification.title}
Level: {qualification.level}
Jurisdiction: {qualification.jurisdiction}
Description: {qualification.description}
Competencies: {json.dumps(competency_names)}

Return concise JSON. Explain informational relationships and possible professional pathways.
Never claim authenticity, accreditation, official recognition, or legal equivalence."""
    schema = {
        "type": "object",
        "properties": {
            "summary": {"type": "string"},
            "relationship_explanations": {"type": "array", "items": {"type": "string"}},
            "suggested_pathways": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["summary", "relationship_explanations", "suggested_pathways"],
    }
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json", "response_schema": schema, "temperature": 0.2},
    )
    return validate_ai_intelligence(json.loads(response.text))

