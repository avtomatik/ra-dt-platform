"""Read-only diagnostic; run inside an existing RADP container.
Use UUID arguments from sys.argv. Output only presence, validity and equality
flags, never actual certificate attributes or DER data.
"""

import json
import re
import sys
from uuid import UUID

from cryptography import x509

from radp.bootstrap.runtime import get_container

GID_OID = "1.2.643.3.168.7"


def describe(values):
    return {
        "count": len(values),
        "all_decimal": bool(values)
        and all(
            isinstance(v, str) and re.fullmatch(r"[0-9]+", v) is not None
            for v in values
        ),
    }


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: audit-gid.py CERTIFICATE_UUID [UUID ...]")
    repository = get_container().certificate_repository
    for value in sys.argv[1:]:
        certificate_id = UUID(value)
        certificate = repository.get(certificate_id)
        if certificate is None:
            print(json.dumps({"id": str(certificate_id), "found": False}))
            continue
        metadata = certificate.metadata.raw_name_attributes
        ra = [metadata[GID_OID]] if GID_OID in metadata else []
        stored = [
            a.value
            for a in certificate.x509.subject.attributes
            if a.oid == GID_OID
        ]
        result = {
            "id": str(certificate_id),
            "found": True,
            "ra": describe(ra),
            "persisted_subject": describe(stored),
            "ra_matches_persisted_subject": ra == stored,
        }
        try:
            parsed = x509.load_der_x509_certificate(
                bytes.fromhex(certificate.x509.der_hex)
            )
            actual = [
                a.value
                for a in parsed.subject
                if a.oid.dotted_string == GID_OID
            ]
            result.update(
                der=describe(actual),
                der_matches_persisted_subject=actual == stored,
                der_matches_ra=actual == ra,
            )
        except Exception as exc:
            result["der_error_type"] = type(exc).__name__
        print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
