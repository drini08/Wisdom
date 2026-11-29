import pytest

from credentials.services.intelligence import validate_ai_intelligence


def test_ai_intelligence_rejects_authoritative_equivalence_claims():
    with pytest.raises(ValueError, match="authoritative recognition"):
        validate_ai_intelligence({
            "summary": "These qualifications are officially equivalent.",
            "relationship_explanations": [],
            "suggested_pathways": [],
        })


def test_ai_intelligence_always_adds_non_authoritative_disclaimer():
    result = validate_ai_intelligence({
        "summary": "This qualification develops electrical systems knowledge.",
        "relationship_explanations": ["Power distribution supports industrial systems work."],
        "suggested_pathways": ["Industrial safety training"],
    })

    assert result["authoritative"] is False
    assert "does not establish authenticity" in result["disclaimer"]

