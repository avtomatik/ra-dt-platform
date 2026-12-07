import logging

from fastapi import APIRouter, Depends, HTTPException, status

from radp.bootstrap.container import Container
from radp.bootstrap.runtime import get_container

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", include_in_schema=False)
def live() -> dict[str, str]:
    """Cheap process liveness: no database, network, or RA dependency."""
    return {"status": "alive"}


@router.get("/ready", include_in_schema=False)
def ready(runtime: Container = Depends(get_container)) -> dict[str, str]:
    """Local readiness: DB accessible; upstream RA may be offline by design."""
    try:
        runtime.database.ping()
    except Exception:
        logging.getLogger(__name__).warning(
            "Readiness database check failed", exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database unavailable",
        ) from None
    return {"status": "ready"}


@router.get("")
def health(runtime: Container = Depends(get_container)):
    settings = runtime.settings
    tables = runtime.database.list_tables()
    return {
        "status": "ok",
        "transport_mode": settings.transport.mode.value,
        "api_base_url": str(settings.remote_ra.base_url),
        "curl_path": str(settings.transport.curl_path),
        "cert_thumbprint_set": bool(settings.transport.cert_thumbprint),
        "database": settings.database.database,
        "database_tables": tables,
    }
