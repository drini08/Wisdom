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

Write-Output "Credential: $($issued.identifier)"
Write-Output "Registry: $($verified.registry_authenticity.status)"
Write-Output "Integrity: $($verified.document_integrity.status)"
Write-Output "Demo issuer signature: $($verified.issuer_key_proof.status)"
Write-Output "Issuer authority: $($verified.issuer_trust.status)"
Write-Output "Validity: $($verified.credential_validity.status)"
Write-Output "Registry TAR: $($issued.registry_reference)"
Write-Output "Certificate: http://127.0.0.1:5173/credentials/$($issued.identifier)"
Write-Output "Verification: http://127.0.0.1:5173/verify/$($issued.identifier)"
Write-Output "Passport: http://127.0.0.1:5173/passport"
