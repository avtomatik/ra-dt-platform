"""Portal dependency boundary: local inventory queries and reporting.
No RA client or CryptoPro transport is constructed by this component.
The combined production runtime continues to use a shared local database.
"""

from functools import cached_property

from radp.application.reporting.certificates import CertificateReportService
from radp.application.reporting.oid_registry import OIDRegistryExporter
from radp.application.reporting.projection import CertificateProjection
from radp.config.settings import ReportingSettings
from radp.infrastructure.persistence.database import Database
from radp.infrastructure.persistence.repositories.certificate_query import (
    CertificateQueryRepository,
)
from radp.infrastructure.persistence.repositories.oid_repository import (
    OIDRepository,
)


class PortalRuntime:
    def __init__(
        self,
        settings: ReportingSettings,
        database: Database,
        oids: OIDRepository,
    ) -> None:
        self.settings = settings
        self.database = database
        self.oids = oids

    @cached_property
    def certificate_queries(self) -> CertificateQueryRepository:
        return CertificateQueryRepository(self.database.engine)

    @cached_property
    def oid_exporter(self) -> OIDRegistryExporter:
        return OIDRegistryExporter(self.oids)

    @cached_property
    def reporting(self) -> CertificateReportService:
        projection = CertificateProjection(
            fields=self.settings.projection_fields
        )
        return CertificateReportService(
            self.certificate_queries, projection=projection
        )
