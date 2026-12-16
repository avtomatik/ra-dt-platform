import logging

from cryptography import x509
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization

from radp.application.ports.oid_repository import OIDRepositoryPort
from radp.domain.certificate.gid import inventory_gid
from radp.domain.certificate.template import decode_microsoft_template_name
from radp.domain.models.attribute import DistinguishedNameAttribute
from radp.domain.models.certificate import Certificate, CertificateLifecycle
from radp.domain.models.extension import Extension
from radp.domain.models.metadata import CertificateMetadata
from radp.domain.models.name import DistinguishedName
from radp.domain.models.public_key import PublicKey
from radp.domain.models.x509 import X509Certificate
from radp.domain.oid import CustomOID, ObjectIdentifier, OIDDefinition
from radp.infrastructure.ra_api.dto.certificate import CertificateDetailDTO

from .decoder import CertificateDecoder

logger = logging.getLogger(__name__)


class CertificateFactory:
    _VERSION_MAPPING = {x509.Version.v1: 1, x509.Version.v3: 3}

    def __init__(
        self,
        oid_repository: OIDRepositoryPort,
        decoder: CertificateDecoder | None = None,
    ) -> None:
        self.oid_repository = oid_repository
        self.decoder = decoder or CertificateDecoder()

    def _resolve_oid(self, oid: ObjectIdentifier) -> OIDDefinition:
        """Resolve a native OID at the string-based registry boundary."""
        identifier = oid.dotted_string
        definition = self.oid_repository.get(identifier)
        if definition is not None:
            return definition
        return self.oid_repository.ensure(identifier)

    def _build_metadata(
        self, dto: CertificateDetailDTO
    ) -> CertificateMetadata:
        return CertificateMetadata(
            id=dto.id,
            serial_number=dto.serial_number,
            thumbprint=dto.thumbprint,
            created_when=dto.created_when,
            not_before=dto.not_before,
            not_after=dto.not_after,
            key_not_after=dto.key_not_after,
            cert_request_id=dto.cert_request_id,
            user_id=dto.user_id,
            folder=dto.folder,
            raw_name_attributes=dict(dto.name_attributes),
        )

    def _build_x509(
        self, cert: x509.Certificate, der: bytes
    ) -> X509Certificate:
        return X509Certificate(
            version=self._version_number(cert.version),
            serial_number=cert.serial_number,
            serial_number_hex=hex(cert.serial_number),
            issuer=self._build_name(cert.issuer),
            subject=self._build_name(cert.subject),
            not_valid_before=cert.not_valid_before_utc,
            not_valid_after=cert.not_valid_after_utc,
            signature_algorithm_oid=cert.signature_algorithm_oid.dotted_string,
            signature_algorithm_name=cert.signature_algorithm_oid._name,
            public_key=self._build_public_key(cert),
            extensions=self._build_extensions(cert),
            signature_hex=cert.signature.hex(),
            tbs_certificate_bytes_hex=cert.tbs_certificate_bytes.hex(),
            der_hex=der.hex(),
        )

    @classmethod
    def _version_number(cls, version: x509.Version) -> int:
        return cls._VERSION_MAPPING[version]

    def _build_public_key(self, cert: x509.Certificate) -> PublicKey:
        oid = cert.public_key_algorithm_oid
        algorithm_oid = oid.dotted_string
        registry = self._resolve_oid(oid)
        algorithm_name = registry.name if registry else None
        try:
            public_key = cert.public_key()
        except UnsupportedAlgorithm:
            return PublicKey(
                algorithm_oid=algorithm_oid,
                algorithm_name=algorithm_name,
                key_size=None,
                fingerprint_sha256=None,
                pem=None,
            )
        public_key_der = public_key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        fingerprint = hashes.Hash(hashes.SHA256())
        fingerprint.update(public_key_der)
        return PublicKey(
            algorithm_oid=algorithm_oid,
            algorithm_name=algorithm_name,
            key_size=getattr(public_key, "key_size", None),
            fingerprint_sha256=fingerprint.finalize().hex(),
            pem=public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            ).decode("ascii"),
        )

    def _build_name(self, name: x509.Name) -> DistinguishedName:
        attributes: list[DistinguishedNameAttribute] = []
        for attribute in name:
            registry = self._resolve_oid(attribute.oid)
            attributes.append(
                DistinguishedNameAttribute(
                    oid=attribute.oid.dotted_string,
                    short_name=registry.short_name if registry else None,
                    name=registry.name if registry else None,
                    value=attribute.value,
                )
            )
        return DistinguishedName(
            rfc4514=name.rfc4514_string(), attributes=attributes
        )

    def _build_extensions(self, cert: x509.Certificate) -> list[Extension]:
        result: list[Extension] = []
        try:
            extensions = cert.extensions
        except (ValueError, UnsupportedAlgorithm):
            logger.warning(
                "Cannot decode extensions of certificate serial=%s; "
                "template metadata may be incomplete",
                getattr(cert, "serial_number", "unknown"),
                exc_info=True,
            )
            return result
        for extension in extensions:
            registry = self._resolve_oid(extension.oid)
            template_oid = None
            template_name = None
            if isinstance(extension.value, x509.MSCertificateTemplate):
                # V2 stores a template OID, not its friendly display name.
                # Resolve it only when the local registry has been curated.
                template_id = extension.value.template_id
                template_oid = template_id.dotted_string
                template_definition = self._resolve_oid(template_id)
                template_name = (
                    template_definition.name or template_definition.description
                )
            elif extension.oid == CustomOID.CERTIFICATE_TEMPLATE_NAME:
                # V1 carries the template's human-readable CN directly in the
                # extension payload, so it does not need an OID lookup.
                raw_value = getattr(extension.value, "value", None)
                template_name = decode_microsoft_template_name(raw_value)
            result.append(
                Extension(
                    oid=extension.oid.dotted_string,
                    short_name=registry.short_name if registry else None,
                    name=registry.name if registry else None,
                    critical=extension.critical,
                    value=(
                        template_oid
                        if template_oid is not None
                        else str(extension.value)
                    ),
                    template_oid=template_oid,
                    template_name=template_name,
                )
            )
        return result

    def create(self, dto: CertificateDetailDTO) -> Certificate:
        der, cert = self.decoder.decode(dto)
        certificate = Certificate(
            certificate_id=dto.id,
            metadata=self._build_metadata(dto),
            x509=self._build_x509(cert, der),
            lifecycle=CertificateLifecycle(
                status=dto.status,
                revoked_when=dto.revoked_when,
                revocation_reason=dto.revocation_reason,
            ),
        )
        inventory_gid(certificate)
        return certificate
