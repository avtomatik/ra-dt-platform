from collections.abc import Sequence

from cryptography.x509.oid import ExtensionOID, NameOID

from radp.domain.certificate.template import stored_template_oid
from radp.domain.models.certificate import Certificate
from radp.domain.oid import CustomOID

from .enums import CertificateClassification
from .models import REPORT_COLUMNS, CertificateInventoryRow


class CertificateProjection:
    """Map the domain certificate into a configurable inventory projection.
    The default projection preserves the complete RADP inventory column set.
    ``fields`` may select a validated subset without changing domain models or
    database persistence. Filtering is deliberately handled by PostgreSQL.
    """

    def __init__(
        self,
        fields: Sequence[str] | None = None,
    ) -> None:
        selected = tuple(fields) if fields is not None else REPORT_COLUMNS
        if not selected:
            raise ValueError("A certificate projection must contain columns.")
        unknown = sorted(set(selected) - set(REPORT_COLUMNS))
        if unknown:
            raise ValueError(
                "Unknown certificate projection field(s): "
                + ", ".join(unknown)
            )
        if len(selected) != len(set(selected)):
            raise ValueError("Certificate projection fields must be unique.")
        self.fields = selected

    @property
    def columns(self) -> tuple[str, ...]:
        return self.fields

    def inventory(self, certificate: Certificate) -> CertificateInventoryRow:
        subject = certificate.subject_by_oid
        template_name_extension = next(
            (
                extension
                for extension in certificate.x509.extensions
                if extension.oid
                == CustomOID.CERTIFICATE_TEMPLATE_NAME.dotted_string
            ),
            None,
        )
        template_info_extension = next(
            (
                extension
                for extension in certificate.x509.extensions
                if extension.oid
                == ExtensionOID.MS_CERTIFICATE_TEMPLATE.dotted_string
            ),
            None,
        )
        # V1 is a name, not an identifier. Keep its classification semantics
        # but only expose the native V2 identifier in this contract field.
        template_oid = (
            stored_template_oid(
                template_info_extension, certificate.x509.der_hex
            )
            if template_info_extension is not None
            else None
        )
        has_template = (
            template_name_extension is not None
            or template_info_extension is not None
        )
        classification = (
            CertificateClassification.CORPORATE
            if has_template
            else CertificateClassification.KEY_CARRIER
        )
        return CertificateInventoryRow(
            ogrn=subject.get(NameOID.OGRN.dotted_string),
            organization_name=subject.get(
                NameOID.ORGANIZATION_NAME.dotted_string
            ),
            gid=subject.get(CustomOID.GID.dotted_string),
            surname=subject.get(NameOID.SURNAME.dotted_string),
            given_name=subject.get(NameOID.GIVEN_NAME.dotted_string),
            organizational_unit_name=subject.get(
                NameOID.ORGANIZATIONAL_UNIT_NAME.dotted_string
            ),
            title=subject.get(NameOID.TITLE.dotted_string),
            common_name=subject.get(NameOID.COMMON_NAME.dotted_string),
            serial_number=certificate.metadata.serial_number,
            snils=subject.get(NameOID.SNILS.dotted_string),
            status=certificate.lifecycle.status.label,
            certificate_template=template_oid,
            revoked_when=certificate.lifecycle.revoked_when,
            not_before=certificate.metadata.not_before,
            not_after=certificate.metadata.not_after,
            classification=classification,
        )

    def select(self, row: CertificateInventoryRow) -> dict:
        return row.model_dump(include=set(self.fields))
