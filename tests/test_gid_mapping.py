"""Synthetic regression reproducing the RA response/SAN mismatch shape."""

import base64
import logging
from zipfile import ZipFile

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding
from test_native_oid_roundtrip import StringOIDRepository
from test_reporting_projection import NOW, make_certificate

from radp.application.reporting.certificates import CertificateReportService
from radp.application.reporting.projection import CertificateProjection
from radp.domain.certificate.factory import CertificateFactory
from radp.domain.certificate.gid import GID_OID, inventory_gid
from radp.domain.models.attribute import DistinguishedNameAttribute
from radp.domain.models.certificate import Certificate
from radp.domain.oid import CustomOID, ExtensionOID, NameOID
from radp.infrastructure.ra_api.dto.certificate import CertificateDetailDTO


def attribute(oid, value):
    return DistinguishedNameAttribute(
        oid=oid, name=None, short_name=None, value=value
    )


@pytest.mark.parametrize("der_gid", ["123456", "synthetic-upn@example.test"])
@pytest.mark.parametrize("with_template", [False, True])
def test_ra_gid_and_san_are_independent(
    der_gid, with_template, caplog, tmp_path
):
    caplog.set_level(logging.WARNING)
    email = "subject@example.test"
    upn = "synthetic-upn@example.test"
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic"),
            x509.NameAttribute(NameOID.GIVEN_NAME, "Имя Отчество"),
            x509.NameAttribute(NameOID.SNILS, "01234567890"),
            x509.NameAttribute(NameOID.EMAIL_ADDRESS, email),
            x509.NameAttribute(CustomOID.ROSATOM_GID, der_gid),
        ]
    )
    key = ec.generate_private_key(ec.SECP256R1())
    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(123)
        .not_valid_before(NOW)
        .not_valid_after(NOW.replace(year=2030))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.OtherName(
                        CustomOID.USER_PRINCIPAL_NAME,
                        bytes([0x0C, len(upn)]) + upn.encode(),
                    )
                ]
            ),
            False,
        )
    )
    if with_template:
        builder = builder.add_extension(
            x509.MSCertificateTemplate(x509.ObjectIdentifier("1.2.3.4"), 1, 0),
            False,
        )
    der = builder.sign(key, hashes.SHA256()).public_bytes(Encoding.DER)
    model = make_certificate(with_template=False)
    dto = CertificateDetailDTO.model_validate(
        {
            "id": str(model.certificate_id),
            "serialNumber": "7B",
            "thumbprint": "a" * 40,
            "notBefore": NOW,
            "notAfter": NOW,
            "keyNotAfter": NOW,
            "createdWhen": NOW,
            "status": "VALID",
            "nameAttributes": {
                GID_OID: "123456",
                NameOID.EMAIL_ADDRESS.dotted_string: email,
            },
            "subject": "CN=Synthetic, 1.2.643.3.168.7=123456",
            "rawCertificate": base64.b64encode(der).decode(),
        }
    )
    certificate = CertificateFactory(StringOIDRepository()).create(dto)
    restored = Certificate.model_validate(certificate.immutable_payload())
    assert restored.subject_by_oid[GID_OID] == der_gid  # never rewrite DER
    assert restored.metadata.raw_name_attributes[GID_OID] == "123456"
    assert (
        restored.subject_by_oid[NameOID.EMAIL_ADDRESS.dotted_string] == email
    )
    assert (
        ExtensionOID.SUBJECT_ALTERNATIVE_NAME.dotted_string
        in restored.extension_by_oid
    )
    row = CertificateProjection().inventory(restored)
    assert row.gid == 123456
    assert row.snils == "01234567890"
    assert row.certificate_template == ("1.2.3.4" if with_template else None)
    assert ("RA/DER GID disagreement" in caplog.text) == (der_gid != "123456")
    assert upn not in caplog.text

    class Query:
        def list_for_report(self, filters, *, limit=None):
            return [restored]

    report = CertificateReportService(Query(), exports_dir=tmp_path)
    assert report.project_first()[0]["gid"] == 123456
    output = report.export_excel().path
    with ZipFile(output) as workbook:
        xml = workbook.read("xl/worksheets/sheet1.xml").decode()
        assert '<c r="C2"><v>123456</v></c>' in xml


def test_invalid_or_ambiguous_gid_is_diagnostic_not_a_report_failure(caplog):
    certificate = make_certificate(with_template=False)
    certificate.metadata.raw_name_attributes[GID_OID] = (
        "not-a-gid@example.test"
    )
    assert CertificateProjection().inventory(certificate).gid is None
    assert "Invalid GID" in caplog.text
    assert "not-a-gid@example.test" not in caplog.text
    certificate.metadata.raw_name_attributes.clear()
    certificate.x509.subject.attributes.append(attribute(GID_OID, "456"))
    assert inventory_gid(certificate) is None
    assert "Ambiguous DER GID" in caplog.text


def test_no_gid_never_uses_email_or_given_name():
    certificate = make_certificate(with_template=False)
    certificate.x509.subject.attributes[:] = [
        attribute(NameOID.EMAIL_ADDRESS.dotted_string, "someone@example.test"),
        attribute(NameOID.GIVEN_NAME.dotted_string, "123456"),
    ]
    assert inventory_gid(certificate) is None


def test_legacy_persisted_gid_mismatch_recovers_explicit_ra_value(caplog):
    certificate = make_certificate(with_template=False)
    payload = certificate.immutable_payload()
    payload["metadata"]["raw_name_attributes"][GID_OID] = "123456"
    for entry in payload["x509"]["subject"]["attributes"]:
        if entry["oid"] == GID_OID:
            entry["value"] = "legacy-corruption@example.test"
    restored = Certificate.model_validate(payload)
    assert CertificateProjection().inventory(restored).gid == 123456
    assert "RA/DER GID disagreement" in caplog.text
    assert restored.subject_by_oid[GID_OID] == "legacy-corruption@example.test"
