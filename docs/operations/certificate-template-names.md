# Certificate-template name resolution

RADP supports the two Microsoft certificate-template extension versions:

- **V1 — `1.3.6.1.4.1.311.20.2`:** carries the human-readable template name.
  Microsoft specifies a DER `SEQUENCE` containing a `UTF8String`. RADP also
  accepts the bare `BMPString` form encountered in deployed certificates.
- **V2 — `1.3.6.1.4.1.311.21.7`:** carries a template OID and optional version
  numbers. The OID identifies the issuing CA's template; it is not itself a
  human-readable template name.

The inventory contract `certificate_template` is the inner V2 OID as a dotted
string, regardless of whether the registry has a friendly name. When both
extensions exist, V2 supplies the identifier. V1-only certificates have a null
identifier but retain their decoded name in metadata and remain classified as
corporate. Names are not interchangeable with identifiers.

## Curating a V2 template name

The actual template identifiers are specific to the issuing CA's template
catalogue. Obtain the authoritative display names from the CA administrator.
Then, with the RADP environment configured and the database available:

1. Export the current registry to its seed file:

   ```bash
   uv run python -m radp oid export
   ```

2. Edit `data/seed/oid_registry.json`. Find the entry whose `oid` equals the
   V2 `templateID` and populate its `name` with the authoritative friendly
   template name (or its `description` if that is the agreed convention). Do not
   change the built-in extension OID entry; the entry to enrich is the template
   identifier contained inside the V2 extension.

3. Merge the enriched metadata into the database:

   ```bash
   uv run python -m radp oid sync
   ```

The registry synchronizer fills missing metadata without overwriting values
already curated in the database. Registry changes do not affect the canonical identifier in reports.

## Existing stored certificates

Older payloads may lack `template_oid`. The reporting projection recognizes
historical V2 representations in `template_oid` or `value` and validates the
identifier with cryptography. If those cannot supply an identifier and stored
DER is present, it decodes the native V2 extension from DER. No database write,
RA refresh or per-report registry lookup is required. The V1 decoder and
legacy V1 decoder are retained, but V1 names are not used as OIDs.

## Operational validation

Compare a sample of actual certificates with the issuing CA catalogue and
native cryptography parsing; include V1-only, V2-only, both, unmapped V2, and
historical payloads. No production database was used for this correction.
