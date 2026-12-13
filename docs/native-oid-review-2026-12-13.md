# Native OID review — 13 December 2026

Baseline: user-supplied `radp(1).zip`, RADP 0.6.0. Candidate only;
no production deployment performed. The previous stabilization candidate was
used only for comparison and recovery of the bounded curl diagnostic.

## OID policy

- Use native `NameOID`, `ExtensionOID` and other relevant cryptography OID
  classes; no duplicate standard OID enum. Retain the nine supplied custom
  `ObjectIdentifier` constants, with their values unchanged.
- In certificate extraction, compare native OIDs directly. The factory accepts
  native OIDs for registry resolution and converts to `.dotted_string` before
  using the existing string-based repository port.
- Keep JSONB, registry rows, report projections and SQL filters string-based.
  No `str(ObjectIdentifier)`, new serializers, database migration or bulk
  certificate resynchronization is needed.
- Extract V2 template identifiers directly from `MSCertificateTemplate.template_id`.
  Retain V1 decoding, template classification and historical JSONB/DER fallback.
- Preserve existing registry labels and metadata, and do not alter the supplied
  `CertificateInventoryRow` or its 15 export columns.

## Reconciled regressions

The original supplied ZIP had 113 passing and 34 failing tests. Fixes include:
wrong `NameOID.MS_CERTIFICATE_TEMPLATE` test references; an outdated assumption
that native OID keys are string-compatible; stale GID and folder fixture
expectations; and restoration of the prior safe curl diagnostic instead of
logging full headers and failed subprocess output. Curl command behavior is
unchanged; real CryptoPro error 58 remains a target-environment diagnostic task.

The supplied inventory model already changed GID from string to integer compared
with the previous candidate. This change is preserved, not introduced here.
Numeric text is converted to integer during report projection, losing leading
zeros; nonnumeric text fails validation. The JSONB GID query intentionally
continues exact string matching. Verify production GID populations and the
third-party contract before rollout. Do not silently drop or coerce malformed
identifiers. The supplied seed GID rename is retained; bootstrap only fills
missing registry metadata and does not overwrite existing populated labels.

## Validation

- Local Python 3.13.5 / cryptography 46.0.4: 149 passing tests, including a
  synthetic DER -> factory -> string registry -> JSON -> inventory round trip.
- Offline tooling fixture suite passed (image manifest, package builder,
  environment decryption, local APT fixture and syntax checks).
- Offline Python files parsed with Python 3.7 grammar; this is not runtime
  verification under Python 3.7.3.
- `uv lock --check --offline` passed. `uv sync --locked --offline` could not
  install the locked dependencies because required wheels are not cached.
  In particular the lock uses cryptography 51.0.1, not the locally installed
  46.0.4. Run `uv sync --locked`, `uv run --locked pytest` and
  `uv run --locked ruff check .` in the development environment.
- No live PostgreSQL, Docker/Astra, CryptoPro, real GOST or RA tests; Ruff and
  ShellCheck unavailable locally. The optional HTTP transport was not exercised.

The version remains 0.6.0. No change to dependencies, lock, production Compose,
config, database schema or future Collector/Portal plan.
