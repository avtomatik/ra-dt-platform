from datetime import datetime, timezone
from uuid import uuid4

import pytest
from cryptography.x509.oid import ExtensionOID, NameOID

from radp.application.reporting.enums import CertificateClassification
from radp.application.reporting.models import REPORT_COLUMNS
from radp.application.reporting.projection import CertificateProjection
from radp.domain.models.attribute import DistinguishedNameAttribute
from radp.domain.models.certificate import (
    Certificate,
    CertificateLifecycle,
    CertificateStatus,
)
from radp.domain.models.extension import Extension
from radp.domain.models.metadata import CertificateMetadata
from radp.domain.models.name import DistinguishedName
from radp.domain.models.public_key import PublicKey
from radp.domain.models.x509 import X509Certificate
from radp.domain.oid import CustomOID

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def make_certificate(*, with_template: bool) -> Certificate:
    certificate_id = uuid4()
    subject = DistinguishedName(
        rfc4514="CN=Test",
        attributes=[
            DistinguishedNameAttribute(
                oid=CustomOID.ROSATOM_GID.dotted_string,
                short_name="GID",
                name="GID",
                value="123",
            ),
            DistinguishedNameAttribute(
                oid=NameOID.COMMON_NAME.dotted_string,
                short_name="CN",
                name="Common Name",
                value="Test subject",
            ),
        ],
    )
    extensions = []
    if with_template:
        extensions.append(
            Extension(
                oid=ExtensionOID.MS_CERTIFICATE_TEMPLATE.dotted_string,
                short_name="CERTIFICATE_TEMPLATE",
                name="Certificate Template",
                critical=False,
                value="MSCertificateTemplate(...) ",
                template_oid="1.2.3.4",
                template_name="Corporate Signing",
            )
        )
    return Certificate(
        certificate_id=certificate_id,
        metadata=CertificateMetadata(
            id=certificate_id,
            serial_number="01AB",
            thumbprint="a" * 40,
            created_when=NOW,
            not_before=NOW,
            not_after=datetime(2030, 1, 1, tzinfo=timezone.utc),
            key_not_after=datetime(2028, 1, 1, tzinfo=timezone.utc),
            cert_request_id=None,
            user_id=None,
            folder="production",
            raw_name_attributes={},
        ),
        x509=X509Certificate(
            version=3,
            serial_number=123,
            serial_number_hex="0x7b",
            issuer=DistinguishedName(rfc4514="", attributes=[]),
            subject=subject,
            not_valid_before=NOW,
            not_valid_after=datetime(2030, 1, 1, tzinfo=timezone.utc),
            signature_algorithm_oid="1.2.3",
            signature_algorithm_name="test",
            public_key=PublicKey(
                algorithm_oid="1.2.3",
                algorithm_name="test",
                key_size=256,
                fingerprint_sha256=None,
                pem=None,
            ),
            extensions=extensions,
            signature_hex="",
            tbs_certificate_bytes_hex="",
            der_hex="",
        ),
        lifecycle=CertificateLifecycle(status="VALID"),
    )


def test_default_projection_retains_existing_inventory_columns():
    projection = CertificateProjection()
    assert projection.columns == REPORT_COLUMNS
    assert len(projection.columns) == 15


def test_projection_can_select_a_validated_subset_of_columns():
    projection = CertificateProjection(
        fields=("gid", "serial_number", "status")
    )
    row = projection.inventory(make_certificate(with_template=True))
    assert projection.select(row) == {
        "gid": 123,
        "serial_number": "01AB",
        "status": "Действителен",
    }


def test_unknown_projection_field_is_rejected():
    with pytest.raises(ValueError, match="Unknown certificate projection"):
        CertificateProjection(fields=("gid", "unknown_field"))


def test_template_identifier_is_dotted_and_classification_is_available():
    row = CertificateProjection().inventory(
        make_certificate(with_template=True)
    )
    assert row.certificate_template == "1.2.3.4"
    assert row.classification is CertificateClassification.CORPORATE


def test_certificate_without_template_is_classified_as_key_carrier():
    row = CertificateProjection().inventory(
        make_certificate(with_template=False)
    )
    assert row.certificate_template is None
    assert row.classification is CertificateClassification.KEY_CARRIER


def test_classification_does_not_change_existing_export_columns():
    row = CertificateProjection().inventory(
        make_certificate(with_template=True)
    )
    assert tuple(row.model_dump().keys()) == REPORT_COLUMNS


def test_legacy_040_template_value_recovers_inner_oid():
    certificate = make_certificate(with_template=True)
    extension = certificate.x509.extensions[0].model_copy(
        update={
            "template_oid": None,
            "template_name": None,
            "value": (
                "<MSCertificateTemplate(template_id="
                "<ObjectIdentifier(oid=1.2.3.4, name=Unknown OID)>, "
                "major_version=1, minor_version=0)>"
            ),
        }
    )
    certificate = certificate.model_copy(
        update={
            "x509": certificate.x509.model_copy(
                update={"extensions": [extension]}
            )
        }
    )
    row = CertificateProjection().inventory(certificate)
    assert row.certificate_template == "1.2.3.4"


def test_projection_prefers_v2_identifier_when_both_extensions_exist():
    certificate = make_certificate(with_template=True)
    v1_extension = Extension(
        oid=CustomOID.CERTIFICATE_TEMPLATE_NAME.dotted_string,
        short_name="CERTIFICATE_TEMPLATE_NAME",
        name="Microsoft Certificate Template Name",
        critical=False,
        value="historical-extension-value",
        template_name="Employee",
    )
    certificate = certificate.model_copy(
        update={
            "x509": certificate.x509.model_copy(
                update={
                    "extensions": [v1_extension, *certificate.x509.extensions]
                }
            )
        }
    )
    row = CertificateProjection().inventory(certificate)
    assert row.certificate_template == "1.2.3.4"
    assert row.classification is CertificateClassification.CORPORATE


def test_v2_template_with_unmapped_oid_still_exposes_identifier():
    certificate = make_certificate(with_template=True)
    extension = certificate.x509.extensions[0].model_copy(
        update={"template_name": None}
    )
    certificate = certificate.model_copy(
        update={
            "x509": certificate.x509.model_copy(
                update={"extensions": [extension]}
            )
        }
    )
    row = CertificateProjection().inventory(certificate)
    assert row.certificate_template == "1.2.3.4"


@pytest.mark.parametrize("status", list(CertificateStatus))
def test_every_status_projects_without_key_error(status):
    certificate = make_certificate(with_template=True)
    certificate = certificate.model_copy(
        update={"lifecycle": CertificateLifecycle(status=status)}
    )
    row = CertificateProjection().inventory(certificate)
    assert row.status == status.label
    assert row.status
    assert (
        certificate.lifecycle.model_dump(mode="json")["status"] == status.value
    )


def test_v1_only_preserves_classification_without_fabricating_oid():
    certificate = make_certificate(with_template=False)
    certificate.x509.extensions.append(
        Extension(
            oid=CustomOID.CERTIFICATE_TEMPLATE_NAME.dotted_string,
            short_name=None,
            name=None,
            critical=False,
            value="legacy",
            template_name="Employee",
        )
    )
    row = CertificateProjection().inventory(certificate)
    assert row.certificate_template is None
    assert row.classification is CertificateClassification.CORPORATE


@pytest.mark.parametrize(
    "template_oid,value,expected",
    [
        (None, "1.2.3.4", "1.2.3.4"),
        (
            "<ObjectIdentifier(oid=1.2.3.4, name=Unknown OID)>",
            "old",
            "1.2.3.4",
        ),
        (None, "<ObjectIdentifier(oid=1.2.3.4, name=Unknown OID)>", "1.2.3.4"),
        ("1.2.3.4", "<broken>", "1.2.3.4"),
        ("bad", "1.2.3.4", "1.2.3.4"),
        (None, "friendly name", None),
        (None, "<ObjectIdentifier(oid=9.9.9, name=Unknown OID)>", None),
        (None, "1.3.6.1.4.1.311.21.7", None),
        (None, "1.3.6.1.4.1.311.20.2", None),
        (None, "1.2.3.4 trailing text", None),
    ],
)
def test_historical_template_values(template_oid, value, expected):
    certificate = make_certificate(with_template=True)
    extension = certificate.x509.extensions[0]
    extension = extension.model_copy(
        update={"template_oid": template_oid, "value": value}
    )
    certificate = certificate.model_copy(
        update={
            "x509": certificate.x509.model_copy(
                update={"extensions": [extension]}
            )
        }
    )
    row = CertificateProjection().inventory(certificate)
    assert row.certificate_template == expected


def test_all_status_workbook_contains_dotted_identifiers(tmp_path):
    from zipfile import ZipFile

    from radp.application.reporting.certificates import (
        CertificateReportService,
    )

    certificates = []
    for status in CertificateStatus:
        certificate = make_certificate(with_template=True)
        certificate = certificate.model_copy(
            update={"lifecycle": CertificateLifecycle(status=status)}
        )
        certificates.append(certificate)

    class Query:
        def list_for_report(self, filters, limit=None):
            return certificates

    artifact = CertificateReportService(
        Query(), exports_dir=tmp_path
    ).export_excel()
    with ZipFile(artifact.path) as workbook:
        strings = workbook.read("xl/sharedStrings.xml").decode()
        assert "1.2.3.4" in strings
        assert "Corporate Signing" not in strings
        for status in CertificateStatus:
            assert status.label in strings


def test_all_export_endpoint_handles_key_expired(tmp_path):
    from io import BytesIO
    from types import SimpleNamespace
    from zipfile import ZipFile

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from radp.application.reporting.certificates import (
        CertificateReportService,
    )
    from radp.bootstrap.runtime import get_container
    from radp.interfaces.api.export import router

    certificate = make_certificate(with_template=True).model_copy(
        update={"lifecycle": CertificateLifecycle(status="KeyExpired")}
    )

    class Query:
        def list_for_report(self, filters, limit=None):
            assert filters.status.value == "ALL"
            return [certificate]

    app = FastAPI()
    app.include_router(router)
    service = CertificateReportService(Query(), exports_dir=tmp_path)
    app.dependency_overrides[get_container] = lambda: SimpleNamespace(
        reporting=service
    )
    with TestClient(app) as client:
        response = client.get("/export/certificates?status=ALL")
    assert response.status_code == 200
    with ZipFile(BytesIO(response.content)) as workbook:
        strings = workbook.read("xl/sharedStrings.xml").decode()
        assert CertificateStatus.KEY_EXPIRED.label in strings
        assert "1.2.3.4" in strings
