"""Application factory. Run with: uvicorn --factory autonomous_merchant_ai.api.app:create_app"""

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

from autonomous_merchant_ai.agent.loop import Agent
from autonomous_merchant_ai.agent.planner import ToolPlanner
from autonomous_merchant_ai.api.deps import Services
from autonomous_merchant_ai.api.middleware import RequestIdMiddleware
from autonomous_merchant_ai.api.routes import chat, shop, system
from autonomous_merchant_ai.config.settings import Settings, load_settings
from autonomous_merchant_ai.data.seed import demo_data
from autonomous_merchant_ai.data.sqlite import SQLiteRepository
from autonomous_merchant_ai.memory.store import InMemoryConversationStore
from autonomous_merchant_ai.observability.log import configure_logging
from autonomous_merchant_ai.observability.usage import UsageTracker
from autonomous_merchant_ai.providers.base import ModelProvider
from autonomous_merchant_ai.providers.hub import ModelHub
from autonomous_merchant_ai.providers.types import Capability
from autonomous_merchant_ai.tools.base import ToolContext
from autonomous_merchant_ai.tools.registry import default_registry

STATIC_DIR = Path(__file__).parent / "static"


class ConsoleFiles(StaticFiles):
    """The web console. Browsers revalidate every file, so an upgrade never mixes old and new."""

    def file_response(
        self,
        full_path: str | os.PathLike[str],
        stat_result: os.stat_result,
        scope: Scope,
        status_code: int = 200,
    ) -> Response:
        response = super().file_response(full_path, stat_result, scope, status_code)
        response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(
    settings: Settings | None = None,
    *,
    providers: Mapping[str, ModelProvider] | None = None,
) -> FastAPI:
    """Build the app. Config errors (bad YAML, unknown provider, missing capability) fail here."""
    settings = settings or load_settings()
    configure_logging(settings.log_level)
    usage = UsageTracker()
    hub = ModelHub.from_settings(settings, usage, providers)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        repo = await SQLiteRepository.connect(settings.data.sqlite_path)
        if settings.data.seed_demo_data and await repo.is_empty():
            await repo.insert(demo_data(datetime.now(UTC)))
        tools = default_registry()
        tool_context = ToolContext(repo=repo)
        planner = (
            ToolPlanner(hub.llm("router"), tools) if hub.has(Capability.LLM, "router") else None
        )
        agent = Agent(
            llm=hub.llm(),
            tools=tools,
            memory=InMemoryConversationStore(settings.memory.max_messages),
            tool_context=tool_context,
            settings=settings,
            planner=planner,
        )
        app.state.services = Services(
            agent=agent,
            usage=usage,
            settings=settings,
            hub=hub,
            tools=tools,
            tool_context=tool_context,
        )
        try:
            yield
        finally:
            await repo.close()
            await hub.aclose()

    app = FastAPI(title="Autonomous Merchant AI", version="0.1.0", lifespan=lifespan)
    app.add_middleware(RequestIdMiddleware)
    app.include_router(system.router)
    app.include_router(chat.router)
    app.include_router(shop.router)
    app.mount("/", ConsoleFiles(directory=STATIC_DIR, html=True), name="web")
    return app
