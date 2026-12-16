from types import SimpleNamespace

from radp.bootstrap.container import Container
from radp.config.settings import ReportingSettings
from radp.portal.runtime import PortalRuntime


def test_portal_reporting_does_not_construct_collector(monkeypatch):
    settings = SimpleNamespace(reporting=ReportingSettings())
    runtime = Container(settings)
    runtime.__dict__["database"] = SimpleNamespace(engine=None)
    runtime.__dict__["oid_repository"] = object()
    assert isinstance(runtime.portal, PortalRuntime)
    assert runtime.reporting is runtime.portal.reporting
    assert runtime.certificate_queries is runtime.portal.certificate_queries
    assert "collector" not in runtime.__dict__
    assert runtime.portal.database is runtime.database
