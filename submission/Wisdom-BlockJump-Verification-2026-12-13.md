# Wisdom submission verification - 13 December 2026

## Tested revision

Code commit: [13311a0b7944e151acfcefba4e9e41d1eca747d5](https://github.com/drini08/Wisdom/commit/13311a0b7944e151acfcefba4e9e41d1eca747d5), published on origin/main. The tracked code tree was clean for the post-commit live rehearsal; local submission artifacts and render files were untracked.

## Commands and results

- Backend pytest suite: **42 passed**.
- Frontend Vitest suite: **7 passed**.
- TypeScript check and Vite production build: **passed**.
- examples/try-live-demo.ps1 against the local Wisdom API and Compellio Registry: **passed**. The local issuer access key was used but is omitted here.
- examples/try-external-registry.py against the same local Registry and Wisdom API: **passed**. The external fictional record was registered directly in Compellio, not through Wisdom issuance.

The fresh post-commit issue was fictional credential WIS-2026-68C4055B. Issuance, the graduate passport and employer verification all returned urn:tar:eip155.31337:0x5fc8d32690cc91d4c39d9d3abcbd16989f875707. A fresh verification read returned reference_match=true, version 1, checksum 0x381BD4ECC962A0775B154034D747C118D643A42A1195440E856FECFBD63D8B49, Registry record verified, payload integrity verified, lifecycle active and demo-key signature verified. Issuer identity stayed self_asserted.

The separate external record EXTERNAL-0ED7AE3D7E returned TAR urn:tar:eip155.31337:0x0165878a594ca255338adfa4d48449f69242eb8f. Wisdom found that exact TAR and matched the Registry payload checksum. Issuer identity and diploma validity remained unconfirmed.

## Video and limits

The [1:06 Google Drive recording](https://drive.google.com/file/d/19yYXTt0LxRX954a5oM3TrIJHqOOM4xVT/view?usp=drive_link) shows a different fresh fictional credential, WIS-2026-F205DFF9, moving from issue to passport to employer check with the same TAR. On 13 December, Google Drive displayed **Anyone with the link can view**, **Viewer**, and **no sign-in required**. The video reflects the UI changes now in the tested code commit.

All evidence uses a local Compellio Registry with Anvil and synthetic people and institutions. The Registry match and checksum support record and payload integrity; the demo signature supports continuity with a local demo key. They do not prove real institutional authority, accreditation, holder identity, or production readiness. Organizer upload and receipt are separate from this repository and were not performed here.
