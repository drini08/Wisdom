from credentials.services.eligibility import evaluate_requirements


def test_missing_mandatory_requirement_prevents_met_result():
    requirements = [
        {"id": "degree", "kind": "qualification", "value": "Electrical Engineering Degree", "mandatory": True},
        {"id": "safety", "kind": "qualification", "value": "Industrial Safety Certificate", "mandatory": True},
        {"id": "cad", "kind": "competency", "value": "CAD", "mandatory": False},
    ]
    credentials = [
        {
            "qualification": "Electrical Engineering Degree",
            "competencies": ["Circuit Analysis", "CAD"],
            "registry_verified": True,
            "valid": True,
        }
    ]

    result = evaluate_requirements(requirements, credentials)

    assert result["status"] == "partially_met"
    assert result["mandatory_satisfied"] == ["degree"]
    assert result["mandatory_missing"] == ["safety"]
    assert result["optional_coverage"] == 100


def test_expired_credential_does_not_satisfy_mandatory_requirement():
    requirements = [
        {"id": "safety", "kind": "qualification", "value": "Industrial Safety Certificate", "mandatory": True}
    ]
    credentials = [
        {
            "credential_id": "WIS-EXPIRED",
            "qualification": "Industrial Safety Certificate",
            "competencies": ["Hazard Control"],
            "registry_verified": True,
            "valid": False,
        }
    ]

    result = evaluate_requirements(requirements, credentials)

    assert result["status"] == "not_met"
    assert result["mandatory_missing"] == ["safety"]
    assert result["invalid_credentials"] == ["WIS-EXPIRED"]


def test_unverified_credential_cannot_produce_fully_met_result():
    requirements = [
        {"id": "degree", "kind": "qualification", "value": "Electrical Engineering Degree", "mandatory": True}
    ]
    credentials = [
        {
            "qualification": "Electrical Engineering Degree",
            "competencies": [],
            "registry_verified": False,
            "valid": True,
        }
    ]

    result = evaluate_requirements(requirements, credentials)

    assert result["status"] == "unable_to_determine"
    assert result["mandatory_missing"] == ["degree"]

