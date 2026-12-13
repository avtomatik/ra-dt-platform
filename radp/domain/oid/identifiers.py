from cryptography.x509.oid import ObjectIdentifier


class CustomOID:
    """RADP-specific OIDs not provided by cryptography's OID classes.

    Use native library constants for standard OIDs and dotted strings at
    JSON, registry, SQL and report boundaries.
    """

    ###########################################################################
    # Russian subject attributes
    ###########################################################################
    GID = ObjectIdentifier("1.2.643.3.168.7")
    LEGAL_ENTITY_INN = ObjectIdentifier("1.2.643.100.4")
    ###########################################################################
    # Microsoft
    ###########################################################################
    USER_PRINCIPAL_NAME = ObjectIdentifier("1.3.6.1.4.1.311.20.2.3")
    CERTIFICATE_TEMPLATE_NAME = ObjectIdentifier("1.3.6.1.4.1.311.20.2")
    ###########################################################################
    # Russian certificate extensions
    ###########################################################################
    SIGNATURE_DEVICE = ObjectIdentifier("1.2.643.100.111")
    ISSUER_SIGNATURE_AND_CA_TOOLS = ObjectIdentifier("1.2.643.100.112")
    IDENTITY_VERIFICATION_METHOD = ObjectIdentifier("1.2.643.100.114")
    ###########################################################################
    # GOST algorithms
    ###########################################################################
    GOSTR3410_2012_PUBLIC_KEY_256 = ObjectIdentifier("1.2.643.7.1.1.1.1")
    ###########################################################################
    # Extended Key Usage (EKU)
    ###########################################################################
    SMARTCARD_LOGIN = ObjectIdentifier("1.2.643.3.168.6.1")
