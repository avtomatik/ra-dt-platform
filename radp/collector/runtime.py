"""Collector dependency boundary: RA access and inventory acquisition."""

from functools import cached_property

from radp.application.orchestration.synchronization import (
    SynchronizationOrchestrator,
)
from radp.application.synchronization.certificates import (
    CertificateSynchronizer,
)
from radp.config.settings import Settings
from radp.domain.certificate.factory import CertificateFactory
from radp.infrastructure.persistence.database import Database
from radp.infrastructure.persistence.repositories.certificate_repository import (  # noqa: E501
    CertificateRepository,
)
from radp.infrastructure.persistence.repositories.oid_repository import (
    OIDRepository,
)
from radp.infrastructure.ra_api.client import RAClient
from radp.infrastructure.transport.factory import create_transport


class CollectorRuntime:
    def __init__(
        self, settings: Settings, database: Database, oids: OIDRepository
    ) -> None:
        self.settings = settings
        self.database = database
        self.oids = oids

    @cached_property
    def certificate_repository(self) -> CertificateRepository:
        return CertificateRepository(self.database.engine)

    @cached_property
    def transport(self):
        return create_transport(self.settings)

    @cached_property
    def client(self) -> RAClient:
        return RAClient(
            self.transport, self.settings.remote_ra.certificate_folders
        )

    @cached_property
    def certificate_factory(self) -> CertificateFactory:
        return CertificateFactory(self.oids)

    @cached_property
    def certificate_synchronizer(self) -> CertificateSynchronizer:
        return CertificateSynchronizer(
            self.client, self.certificate_repository, self.certificate_factory
        )

    @cached_property
    def synchronization(self) -> SynchronizationOrchestrator:
        return SynchronizationOrchestrator(self.certificate_synchronizer)
