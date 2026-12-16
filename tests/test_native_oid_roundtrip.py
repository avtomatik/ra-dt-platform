"""Native X.509 extraction across the persisted JSON and report boundary."""

import base64
import json
from datetime import datetime, timezone
from uuid import uuid4

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import (
    ExtensionOID,
    NameOID,
    ObjectIdentifier,
    PublicKeyAlgorithmOID,
    SignatureAlgorithmOID,
)

from radp.application.reporting.projection import CertificateProjection
from radp.domain.certificate.factory import CertificateFactory
from radp.domain.models.certificate import Certificate
from radp.domain.oid import CustomOID, OIDDefinition
from radp.infrastructure.ra_api.dto.certificate import CertificateDetailDTO


class StringOIDRepository:
    def __init__(self):
        self.entries = {}

    def get(self, oid):
        assert type(oid) is str
        return self.entries.get(oid)

    def ensure(self, oid):
        assert type(oid) is str
        assert ObjectIdentifier(oid).dotted_string == oid
        definition = OIDDefinition(oid=oid)
        self.entries[oid] = definition
        return definition


def test_der_to_registry_json_and_inventory():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = datetime(2030, 1, 1, tzinfo=timezone.utc)
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "Native OID test"),
            x509.NameAttribute(NameOID.OGRN, "0123456789012"),
            x509.NameAttribute(NameOID.SNILS, "01234567890"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Example"),
            x509.NameAttribute(CustomOID.ROSATOM_GID, "123"),
        ]
    )
    template = ObjectIdentifier("1.2.3.4")
    der = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(123)
        .not_valid_before(now)
        .not_valid_after(end)
        .add_extension(x509.MSCertificateTemplate(template, 1, 0), False)
        .add_extension(
            x509.UnrecognizedExtension(
                CustomOID.CERTIFICATE_TEMPLATE_NAME, b"\x0c\x08Employee"
            ),
            False,
        )
        .sign(key, hashes.SHA256())
        .public_bytes(serialization.Encoding.DER)
    )
    dto = CertificateDetailDTO(
        id=uuid4(),
        name_attributes={},
        serial_number="7B",
        thumbprint="a" * 40,
        not_before=now,
        not_after=end,
        key_not_after=end,
        created_when=now,
        status="KeyExpired",
        raw_certificate=base64.b64encode(der),
        folder="test",
    )
    repository = StringOIDRepository()
    certificate = CertificateFactory(repository).create(dto)
    payload = json.loads(json.dumps(certificate.immutable_payload()))
    assert payload["x509"]["signature_algorithm_oid"] == (
        SignatureAlgorithmOID.ECDSA_WITH_SHA256.dotted_string
    )
    assert payload["x509"]["public_key"]["algorithm_oid"] == (
        PublicKeyAlgorithmOID.EC_PUBLIC_KEY.dotted_string
    )
    attributes = {
        item["oid"]: item["value"]
        for item in payload["x509"]["subject"]["attributes"]
    }
    assert attributes[CustomOID.ROSATOM_GID.dotted_string] == "123"
    assert attributes[NameOID.SNILS.dotted_string] == "01234567890"
    extensions = {item["oid"]: item for item in payload["x509"]["extensions"]}
    v2 = extensions[ExtensionOID.MS_CERTIFICATE_TEMPLATE.dotted_string]
    assert v2["value"] == v2["template_oid"] == template.dotted_string
    v1 = extensions[CustomOID.CERTIFICATE_TEMPLATE_NAME.dotted_string]
    assert v1["template_name"] == "Employee"
    assert v1["template_oid"] is None
    assert template.dotted_string in repository.entries
    assert CustomOID.ROSATOM_GID.dotted_string in repository.entries
    restored = Certificate.model_validate(
        {**payload, "lifecycle": certificate.lifecycle.model_dump(mode="json")}
    )
    row = CertificateProjection().inventory(restored)
    assert row.gid == 123
    assert row.ogrn == "0123456789012"
    assert row.snils == "01234567890"
    assert row.common_name == "Native OID test"
    assert row.certificate_template == template.dotted_string
    assert row.status == certificate.lifecycle.status.label
