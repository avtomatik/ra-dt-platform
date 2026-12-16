"""Native X.509 namespaces and supplemental profile identifiers.
Keep OIDs native for X.509 operations, dotted strings at JSON/SQL boundaries.
Registry labels are descriptive; they never determine certificate semantics.
"""

from cryptography.x509.oid import (
    AuthorityInformationAccessOID,
    ExtendedKeyUsageOID,
    ExtensionOID,
    NameOID,
    ObjectIdentifier,
    OtherNameFormOID,
    PublicKeyAlgorithmOID,
    SignatureAlgorithmOID,
)

__all__ = [
    "AuthorityInformationAccessOID",
    "CustomOID",
    "ExtendedKeyUsageOID",
    "ExtensionOID",
    "NameOID",
    "ObjectIdentifier",
    "OtherNameFormOID",
    "PublicKeyAlgorithmOID",
    "SignatureAlgorithmOID",
]


class CustomOID:
    """Local additions to the native cryptography namespaces."""

    ###########################################################################
    # Russian distinguished-name attributes.
    ###########################################################################
    INNLE = ObjectIdentifier("1.2.643.100.4")
    OGRNIP = ObjectIdentifier("1.2.643.100.5")
    ###########################################################################
    # Microsoft otherName form and V1 template extension.
    ###########################################################################
    USER_PRINCIPAL_NAME = ObjectIdentifier("1.3.6.1.4.1.311.20.2.3")
    CERTIFICATE_TEMPLATE_NAME = ObjectIdentifier("1.3.6.1.4.1.311.20.2")
    ###########################################################################
    # Russian certificate profile identifiers.
    ###########################################################################
    SUBJECT_SIGN_TOOL = ObjectIdentifier("1.2.643.100.111")
    ISSUER_SIGN_TOOL = ObjectIdentifier("1.2.643.100.112")
    IDENTIFICATION_KIND = ObjectIdentifier("1.2.643.100.114")
    ###########################################################################
    # GOST R 34.10-2012 public key identifiers.
    ###########################################################################
    GOSTR3410_2012_256 = ObjectIdentifier("1.2.643.7.1.1.1.1")
    GOSTR3410_2012_512 = ObjectIdentifier("1.2.643.7.1.1.1.2")
    ###########################################################################
    # Rosatom CA profile: DN attribute and EKU, respectively.
    ###########################################################################
    ROSATOM_GID = ObjectIdentifier("1.2.643.3.168.7")
    ROSATOM_IN_PERSON_IDENTIFICATION = ObjectIdentifier("1.2.643.3.168.6.1")
