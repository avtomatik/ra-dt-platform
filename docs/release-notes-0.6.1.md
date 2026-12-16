# RADP 0.6.1 — OID semantics and production stabilization

Source baseline: `radp-2026-12-16.zip` (commit c2006ea, as supplied).
The production 0.6.0 container replacement succeeded on Astra Linux SE 1.7.8,
Docker 25.0.5.astra3, Compose 1.29.2. Template reporting (frontend and Excel)
was accepted; an Excel export failed when an email-like value was supplied
as an integer GID. PostgreSQL remained online and a verified logical backup
was created. Ofelia remains stopped pending acceptance.

## Evidence and GID policy

The two redacted RA JSON responses both have decimal `nameAttributes` values
under `1.2.643.3.168.7`, an independent DN email under `1.2.840.113549.1.9.1`,
and an email-like otherName display value in SAN (`2.5.29.17`). Their
`rawCertificate` contents are not decodable DER. These samples do not prove
that the current DER decoder or the original CA incorrectly mapped the OID.
The current factory already uses each native X.509 attribute's actual OID,
not registry labels or the RA display DN string.

The 0.6.1 policy explicitly distinguishes the RA inventory GID from a signed
certificate identity claim. For reporting and GID filtering, prefer the RA
`nameAttributes[1.2.643.3.168.7]` value when present. If absent, accept one
unambiguous DER-subject GID. Never substitute given name, email, or SAN/UPN.
Warn (certificate ID only) on RA/DER disagreement, invalid values, or ambiguous
DER fallback. Invalid/ambiguous GID projects as blank instead of aborting the
entire workbook; missing GID remains blank. Preserve both source values without
rewriting the signed subject or stored DER. Use the existing integer report
column; leading-zero text stays intact in persisted attributes, and filters
retain the exact textual matching contract. The RA-precedence policy is an
inventory-reporting decision, not a certificate-validation decision. It should
be reviewed against the live authoritative RA before release acceptance.

The read-only `ops/scripts/audit-gid.py` helper distinguishes a persisted
subject mismatch from a discrepancy in the original DER. Run before resetting
or dropping the inventory. See `offline/upgrade/README.md`.

The OID facade re-exports native `cryptography` namespaces; custom identifiers
use Emulator-compatible names. The corrected Rosatom EKU label is distinct
from Microsoft Smart Card Logon. Registry labels are descriptive only.
References: RFC 9215 sections 4.1, 5.1; Microsoft smart card logon guidance
(https://learn.microsoft.com/en-us/troubleshoot/windows-server/certificates-and-public-key-infrastructure-pki/enabling-smart-card-logon-third-party-certification-authorities).
The Rosatom names are local profile conventions supplied by the operator,
not independently established public standards.

## Compatibility

- No PostgreSQL table, payload schema, or HTTP route change.
- Existing template V2 OID reporting and V1 classification retained.
- Native OID names centralized; custom Python constants intentionally renamed.
- The default runtime and Compose port remain 9000. Application-only builds
  can select 8000 for the existing production Compose files.
- The local mounted OID seed is not silently replaced by image upgrades.
  The new seed is supplied separately; review curated entries before copying.
  Existing database OID labels are not overwritten by the missing-only seed
  merge; a fresh bootstrap reads the reviewed seed.
- Collector and Portal have separate lazy dependency composition boundaries,
  retaining the combined `Container` API/CLI facade and single service.
  No snapshot protocol, separate deployment, authentication, or naming change.
- New application-only upgrade scripts preserve configuration, PostgreSQL,
  volume, CryptoPro mounts and scheduler state. No destructive DB action.

## Acceptance gates

Run `uv run --locked pytest` in the actual builder environment, build the
candidate, perform application-only upgrade and verify live GID export/filter
and template reporting. Inspect GID audit output before any reset. Verify RA
connectivity under the configured application identity. Keep Ofelia stopped
until acceptance and any separately approved reconstruction are complete.
