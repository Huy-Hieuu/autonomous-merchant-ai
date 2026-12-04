from typing import Annotated

from fastapi import APIRouter, Depends

from autonomous_merchant_ai.api.deps import Services, get_services

router = APIRouter(tags=["system"])


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/v1/usage")
async def usage(
    services: Annotated[Services, Depends(get_services)],
) -> dict[str, dict[str, object]]:
    """Requests, tokens and estimated cost per model route since startup."""
    return services.usage.snapshot()
