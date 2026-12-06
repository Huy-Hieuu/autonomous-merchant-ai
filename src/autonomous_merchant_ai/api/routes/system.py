from typing import Annotated

from fastapi import APIRouter, Depends

from autonomous_merchant_ai.api.deps import Services, get_services
from autonomous_merchant_ai.api.schemas import Meta, ProviderInfo, RouteInfo

router = APIRouter(tags=["system"])

ServicesDep = Annotated[Services, Depends(get_services)]


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/v1/usage")
async def usage(services: ServicesDep) -> dict[str, dict[str, object]]:
    """Requests, tokens and estimated cost per model route since startup."""
    return services.usage.snapshot()


@router.get("/v1/meta")
async def meta(services: ServicesDep) -> Meta:
    """The shop, the model routes and the tools this server runs with. No secrets."""
    settings = services.settings
    return Meta(
        merchant=settings.merchant,
        max_steps=settings.agent.max_steps,
        max_messages=settings.memory.max_messages,
        demo_data=settings.data.seed_demo_data,
        providers=[
            ProviderInfo(
                name=name,
                type=provider.config.type,
                base_url=provider.config.base_url,
                capabilities=sorted(provider.capabilities),
            )
            for name, provider in services.hub.providers.items()
        ],
        routes=[
            RouteInfo(capability=capability, route=name, **route.model_dump())
            for capability, routes in settings.models.items()
            for name, route in routes.items()
        ],
        tools=services.tools.specs(),
    )
