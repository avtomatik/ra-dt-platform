"""Rosatom RA inventory GID, distinct from certificate identity claims."""

import logging
import re

from radp.domain.models.certificate import Certificate
from radp.domain.oid import CustomOID

logger = logging.getLogger(__name__)
GID_OID = CustomOID.ROSATOM_GID.dotted_string


def is_gid(value: object) -> bool:
    """GID is decimal text on the wire; do not interpret UPN/email as GID."""
    return (
        isinstance(value, str) and re.fullmatch(r"[0-9]+", value) is not None
    )


def inventory_gid(certificate: Certificate) -> str | None:
    """Use the RA's explicit OID-keyed inventory field when present.
    Preserve DER and RA independently. Disagreements are diagnostic evidence,
    not a reason to rewrite a signed subject or to use SAN as a DN attribute.
    Older records without RA GID may use one unambiguous DER subject value.
    Invalid/ambiguous data is reported explicitly without aborting the export.
    """
    attributes = certificate.metadata.raw_name_attributes
    subject_values = [
        attr.value
        for attr in certificate.x509.subject.attributes
        if attr.oid == GID_OID
    ]
    if GID_OID in attributes:
        value = attributes[GID_OID]
        if subject_values != [value]:
            logger.warning(
                "RA/DER GID disagreement certificate_id=%s; "
                "using explicit RA inventory field, not a signed "
                "identity claim",
                certificate.certificate_id,
            )
    elif not subject_values:
        return None
    elif len(subject_values) == 1:
        value = subject_values[0]
    else:
        logger.warning(
            "Ambiguous DER GID certificate_id=%s; inventory GID unavailable",
            certificate.certificate_id,
        )
        return None
    if not is_gid(value):
        logger.warning(
            "Invalid GID certificate_id=%s; inventory GID unavailable",
            certificate.certificate_id,
        )
        return None
    return value
