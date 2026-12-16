from cryptography.x509.oid import ObjectIdentifier

from radp.domain.oid import CustomOID


def test_custom_gid_identifier_is_native():
    assert isinstance(CustomOID.ROSATOM_GID, ObjectIdentifier)
    assert CustomOID.ROSATOM_GID.dotted_string == "1.2.643.3.168.7"


def test_native_oid_and_persisted_string_keys_are_distinct():
    oid = CustomOID.ROSATOM_GID
    native = {oid: "gid"}
    persisted = {oid.dotted_string: "gid"}
    assert native[ObjectIdentifier("1.2.643.3.168.7")] == "gid"
    assert persisted[oid.dotted_string] == "gid"
    assert oid not in persisted


def test_custom_oid_values_are_preserved():
    expected = {
        "ROSATOM_GID": "1.2.643.3.168.7",
        "INNLE": "1.2.643.100.4",
        "OGRNIP": "1.2.643.100.5",
        "USER_PRINCIPAL_NAME": "1.3.6.1.4.1.311.20.2.3",
        "CERTIFICATE_TEMPLATE_NAME": "1.3.6.1.4.1.311.20.2",
        "SUBJECT_SIGN_TOOL": "1.2.643.100.111",
        "ISSUER_SIGN_TOOL": "1.2.643.100.112",
        "IDENTIFICATION_KIND": "1.2.643.100.114",
        "GOSTR3410_2012_256": "1.2.643.7.1.1.1.1",
        "GOSTR3410_2012_512": "1.2.643.7.1.1.1.2",
        "ROSATOM_IN_PERSON_IDENTIFICATION": "1.2.643.3.168.6.1",
    }
    assert {
        name: value.dotted_string
        for name, value in vars(CustomOID).items()
        if isinstance(value, ObjectIdentifier)
    } == expected
