from cryptography.x509.oid import ObjectIdentifier

from radp.domain.oid import CustomOID


def test_custom_gid_identifier_is_native():
    assert isinstance(CustomOID.GID, ObjectIdentifier)
    assert CustomOID.GID.dotted_string == "1.2.643.3.168.7"


def test_native_oid_and_persisted_string_keys_are_distinct():
    oid = CustomOID.GID
    native = {oid: "gid"}
    persisted = {oid.dotted_string: "gid"}
    assert native[ObjectIdentifier("1.2.643.3.168.7")] == "gid"
    assert persisted[oid.dotted_string] == "gid"
    assert oid not in persisted


def test_custom_oid_values_are_preserved():
    expected = {
        "GID": "1.2.643.3.168.7",
        "LEGAL_ENTITY_INN": "1.2.643.100.4",
        "USER_PRINCIPAL_NAME": "1.3.6.1.4.1.311.20.2.3",
        "CERTIFICATE_TEMPLATE_NAME": "1.3.6.1.4.1.311.20.2",
        "SIGNATURE_DEVICE": "1.2.643.100.111",
        "ISSUER_SIGNATURE_AND_CA_TOOLS": "1.2.643.100.112",
        "IDENTITY_VERIFICATION_METHOD": "1.2.643.100.114",
        "GOSTR3410_2012_PUBLIC_KEY_256": "1.2.643.7.1.1.1.1",
        "SMARTCARD_LOGIN": "1.2.643.3.168.6.1",
    }
    assert {
        name: value.dotted_string
        for name, value in vars(CustomOID).items()
        if isinstance(value, ObjectIdentifier)
    } == expected
