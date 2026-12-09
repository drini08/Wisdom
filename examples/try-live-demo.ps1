param(
    [Parameter(Mandatory = $true)][string]$IssuerKey,
    [string]$ApiBase = 'http://127.0.0.1:8000'
)

$ErrorActionPreference = 'Stop'
$payload = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'demo-credential.json') -Raw | ConvertFrom-Json
$profiles = Invoke-RestMethod -Uri "$ApiBase/api/profiles/"
$profile = $profiles | Where-Object { $_.name -eq $payload.recipient_name } | Select-Object -First 1
if ($profile) {
    $payload | Add-Member -NotePropertyName recipient_profile -NotePropertyValue $profile.id
}

$issued = Invoke-RestMethod -Uri "$ApiBase/api/credentials/" -Method Post -ContentType 'application/json' -Headers @{ 'X-Issuer-Key' = $IssuerKey } -Body ($payload | ConvertTo-Json -Depth 10)
$verified = Invoke-RestMethod -Uri "$ApiBase/api/verify/$($issued.identifier)/"
$passport = Invoke-RestMethod -Uri "$ApiBase/api/credentials/"
$passportRecord = $passport | Where-Object { $_.identifier -eq $issued.identifier } | Select-Object -First 1

if (-not $profile -or $passportRecord.recipient_profile -ne $profile.id) {
    throw 'The issued diploma is not linked to the demonstration graduate passport. Run seed_demo and try again.'
}
if (-not $issued.institution.is_demo) { throw 'This rehearsal expects a clearly labelled fictional institution.' }
if ($issued.registry_reference -ne $passportRecord.registry_reference -or
    $issued.registry_reference -ne $verified.registry_evidence.tar_id -or
    -not $verified.registry_evidence.reference_match) {
    throw 'The issuance, passport and employer TAR references do not match.'
}
if ($verified.registry_authenticity.status -ne 'verified' -or
    $verified.document_integrity.status -ne 'verified' -or
    $verified.registry_lifecycle.status -ne 'active') {
    throw 'The live Registry record, content integrity or current status could not be confirmed.'
}
if ($verified.issuer_key_proof.status -ne 'verified') {
    throw 'No verified demo signature. Run bootstrap_demo_issuer against the live Registry, then issue a fresh diploma.'
}
if ($verified.issuer_trust.status -ne 'self_asserted') { throw 'A fictional institution must remain self-asserted.' }

Write-Output "Credential: $($issued.identifier)"
Write-Output "Registry: $($verified.registry_authenticity.status)"
Write-Output "Integrity: $($verified.document_integrity.status)"
Write-Output "Demo issuer signature: $($verified.issuer_key_proof.status)"
Write-Output "Issuer authority: $($verified.issuer_trust.status)"
Write-Output "Validity: $($verified.credential_validity.status)"
Write-Output "Fictional issuer: $($issued.institution.is_demo)"
Write-Output "Issued TAR: $($issued.registry_reference)"
Write-Output "Passport TAR: $($passportRecord.registry_reference)"
Write-Output "Employer TAR: $($verified.registry_evidence.tar_id)"
Write-Output "Exact reference match: $($verified.registry_evidence.reference_match)"
Write-Output "Current Registry status: $($verified.registry_lifecycle.status)"
Write-Output "Certificate: http://127.0.0.1:5173/credentials/$($issued.identifier)"
Write-Output "Verification: http://127.0.0.1:5173/verify/$($issued.identifier)"
Write-Output "Passport: http://127.0.0.1:5173/passport"
