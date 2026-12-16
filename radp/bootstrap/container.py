"""Combined production composition root; preserves existing API/CLI wiring."""

from functools import cached_property

from radp.application.doctor.service import DoctorService
from radp.application.orchestration.bootstrap import BootstrapOrchestrator
from radp.collector.runtime import CollectorRuntime
from radp.config.paths import OID_REGISTRY_FIXTURE_PATH
from radp.config.settings import Settings, get_settings
from radp.infrastructure.persistence.database import Database
from radp.infrastructure.persistence.repositories.oid_repository import (
    OIDRepository,
)
from radp.portal.runtime import PortalRuntime


class Container:
    """Compatibility facade for the combined collector and portal runtime."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @cached_property
    def database(self) -> Database:
        return Database(self.settings.database.url)

    @cached_property
    def oid_repository(self) -> OIDRepository:
        return OIDRepository(self.database.engine)

    @cached_property
    def collector(self) -> CollectorRuntime:
        return CollectorRuntime(
            self.settings, self.database, self.oid_repository
        )

    @cached_property
    def portal(self) -> PortalRuntime:
        return PortalRuntime(
            self.settings.reporting, self.database, self.oid_repository
        )

    @property
    def certificate_repository(self):
        return self.collector.certificate_repository

    @property
    def certificate_queries(self):
        return self.portal.certificate_queries

    @property
    def transport(self):
        return self.collector.transport

    @property
    def client(self):
        return self.collector.client

    @property
    def certificate_factory(self):
        return self.collector.certificate_factory

    @property
    def certificate_synchronizer(self):
        return self.collector.certificate_synchronizer

    @property
    def synchronization(self):
        return self.collector.synchronization

    @cached_property
    def bootstrap(self) -> BootstrapOrchestrator:
        return BootstrapOrchestrator(
            self.oid_repository, OID_REGISTRY_FIXTURE_PATH
        )

    @property
    def oid_exporter(self):
        return self.portal.oid_exporter

    @property
    def reporting(self):
        return self.portal.reporting

    @cached_property
    def doctor(self) -> DoctorService:
        return DoctorService(
            settings=self.settings,
            database=self.database,
            oids=self.oid_repository,
            certificates=self.certificate_queries,
            client=self.client,
            runtime_ready=True,
        )
