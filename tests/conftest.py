from collections.abc import AsyncIterator
from datetime import UTC, datetime

import pytest

from autonomous_merchant_ai.config.settings import ModelRoute, ProviderConfig, Settings
from autonomous_merchant_ai.data.seed import demo_data
from autonomous_merchant_ai.data.sqlite import SQLiteRepository
from autonomous_merchant_ai.providers.types import Capability
from autonomous_merchant_ai.tools.base import ToolContext

NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)


def fake_settings(*, router: bool = False) -> Settings:
    llm_routes = {"default": ModelRoute(provider="fake", model="fake-strong")}
    if router:
        llm_routes["router"] = ModelRoute(provider="fake", model="fake-cheap")
    return Settings(
        providers={"fake": ProviderConfig(type="fake")},
        models={Capability.LLM: llm_routes},
    )


@pytest.fixture
async def repo() -> AsyncIterator[SQLiteRepository]:
    repository = await SQLiteRepository.connect(":memory:")
    await repository.insert(demo_data(NOW))
    yield repository
    await repository.close()


@pytest.fixture
def ctx(repo: SQLiteRepository) -> ToolContext:
    return ToolContext(repo=repo, now=lambda: NOW)
