from collections.abc import Iterable


def _matches(requirement: dict, credential: dict) -> bool:
    if not credential.get("valid") or not credential.get("registry_verified"):
        return False
    if requirement["kind"] == "qualification":
        return credential.get("qualification", "").casefold() == requirement["value"].casefold()
    if requirement["kind"] == "competency":
        return requirement["value"].casefold() in {
            item.casefold() for item in credential.get("competencies", [])
        }
    if requirement["kind"] == "minimum_level":
        return int(credential.get("qualification_level", 0)) >= int(requirement["value"])
    if requirement["kind"] == "recognized_issuer":
        return credential.get("issuer", "").casefold() == requirement["value"].casefold()
    return False


def evaluate_requirements(requirements: Iterable[dict], credentials: Iterable[dict]) -> dict:
    requirements = list(requirements)
    credentials = list(credentials)
    mandatory = [item for item in requirements if item.get("mandatory", True)]
    optional = [item for item in requirements if not item.get("mandatory", True)]

    satisfied = {
        requirement["id"]
        for requirement in requirements
        if any(_matches(requirement, credential) for credential in credentials)
    }
    mandatory_satisfied = [item["id"] for item in mandatory if item["id"] in satisfied]
    mandatory_missing = [item["id"] for item in mandatory if item["id"] not in satisfied]
    optional_satisfied = [item["id"] for item in optional if item["id"] in satisfied]
    optional_coverage = round(len(optional_satisfied) / len(optional) * 100) if optional else 100
    invalid_credentials = [
        item.get("credential_id")
        for item in credentials
        if not item.get("valid") and item.get("credential_id")
    ]
    unverified = any(item.get("valid") and not item.get("registry_verified") for item in credentials)

    if not mandatory_missing:
        status = "met"
    elif unverified and any(
        requirement["kind"] == "qualification"
        and requirement["value"].casefold() == credential.get("qualification", "").casefold()
        for requirement in mandatory
        for credential in credentials
    ):
        status = "unable_to_determine"
    elif mandatory_satisfied or optional_satisfied:
        status = "partially_met"
    else:
        status = "not_met"

    return {
        "status": status,
        "mandatory_satisfied": mandatory_satisfied,
        "mandatory_missing": mandatory_missing,
        "optional_satisfied": optional_satisfied,
        "optional_coverage": optional_coverage,
        "invalid_credentials": invalid_credentials,
    }

