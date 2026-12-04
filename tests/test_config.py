from pathlib import Path

import pytest

from autonomous_merchant_ai.config.settings import ConfigError, load_settings
from autonomous_merchant_ai.observability.usage import UsageTracker
from autonomous_merchant_ai.providers.hub import ModelHub
from autonomous_merchant_ai.providers.types import Capability

CONFIGS = Path(__file__).parent.parent / "configs"


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text)
    return path


def test_env_vars_and_defaults_are_expanded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MY_KEY", "sk-test")
    monkeypatch.delenv("MY_URL", raising=False)
    settings = load_settings(
        write(
            tmp_path,
            """
providers:
  p: { type: openai_compatible, api_key: "${MY_KEY}", base_url: "${MY_URL:-http://x:1/v1}" }
models:
  llm: { default: { provider: p, model: m } }
""",
        )
    )
    provider = settings.providers["p"]
    assert provider.api_key is not None
    assert provider.api_key.get_secret_value() == "sk-test"
    assert provider.base_url == "http://x:1/v1"


@pytest.mark.parametrize("value", [None, ""])
def test_missing_env_var_fails_clearly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv("NOT_SET_ANYWHERE", raising=False)
    else:
        monkeypatch.setenv("NOT_SET_ANYWHERE", value)
    path = write(
        tmp_path,
        """
providers: { p: { type: openai, api_key: "${NOT_SET_ANYWHERE}" } }
models: { llm: { default: { provider: p, model: m } } }
""",
    )
    with pytest.raises(ConfigError, match="NOT_SET_ANYWHERE is not set"):
        load_settings(path)


def test_route_to_unknown_provider_fails(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        """
providers: { p: { type: fake } }
models: { llm: { default: { provider: nope, model: m } } }
""",
    )
    with pytest.raises(ConfigError, match="unknown provider 'nope'"):
        load_settings(path)


def test_llm_default_route_is_required(tmp_path: Path) -> None:
    path = write(tmp_path, "providers: { p: { type: fake } }\nmodels: { llm: {} }\n")
    with pytest.raises(ConfigError, match=r"models\.llm\.default is required"):
        load_settings(path)


def test_unsupported_capability_fails_at_load(tmp_path: Path) -> None:
    settings = load_settings(
        write(
            tmp_path,
            """
providers: { p: { type: fake } }
models:
  llm: { default: { provider: p, model: m } }
  vision: { default: { provider: p, model: m } }
""",
        )
    )
    with pytest.raises(ConfigError, match="does not support 'vision'"):
        ModelHub.from_settings(settings, UsageTracker())


def test_unknown_provider_type_fails(tmp_path: Path) -> None:
    settings = load_settings(
        write(
            tmp_path,
            """
providers: { p: { type: carrier-pigeon } }
models: { llm: { default: { provider: p, model: m } } }
""",
        )
    )
    with pytest.raises(ConfigError, match="unknown provider type 'carrier-pigeon'"):
        ModelHub.from_settings(settings, UsageTracker())


@pytest.mark.parametrize("name", sorted(p.name for p in CONFIGS.glob("*.yaml")))
def test_shipped_configs_load(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = load_settings(CONFIGS / name)
    hub = ModelHub.from_settings(settings, UsageTracker())
    assert hub.has(Capability.LLM)
