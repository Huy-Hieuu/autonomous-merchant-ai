"""All runtime settings: one YAML file with `${ENV_VAR}` and `${ENV_VAR:-default}` expansion.

The file path comes from `AMAI_CONFIG` (default `configs/demo.yaml`). Secrets
stay in the environment and are referenced from YAML, never written into it.
"""

import os
import re
from pathlib import Path
from typing import Any, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from autonomous_merchant_ai.providers.types import Capability

CONFIG_ENV_VAR = "AMAI_CONFIG"
DEFAULT_CONFIG_PATH = Path("configs/demo.yaml")

_ENV_REF = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")


class ConfigError(ValueError):
    """The configuration file is missing, malformed or inconsistent."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProviderConfig(_Strict):
    """Connection settings for one provider. `type` picks the implementation."""

    type: str
    base_url: str | None = None
    api_key: SecretStr | None = None
    timeout_s: float = 60.0
    max_retries: int = Field(default=2, ge=0)
    options: dict[str, Any] = Field(default_factory=dict)


class Pricing(_Strict):
    """USD per one million tokens, used for cost counters."""

    input_per_1m: float = 0.0
    output_per_1m: float = 0.0


class ModelRoute(_Strict):
    """Which provider and model serve one named route, e.g. `llm.router`."""

    provider: str
    model: str
    params: dict[str, Any] = Field(default_factory=dict)
    pricing: Pricing = Pricing()


class MerchantSettings(_Strict):
    name: str = "Demo Shop"
    currency: str = "USD"


class AgentSettings(_Strict):
    max_steps: int = Field(default=6, ge=1)


class MemorySettings(_Strict):
    max_messages: int = Field(default=40, ge=2)


class DataSettings(_Strict):
    sqlite_path: str = ":memory:"
    seed_demo_data: bool = True


class Settings(_Strict):
    log_level: str = "INFO"
    merchant: MerchantSettings = MerchantSettings()
    agent: AgentSettings = AgentSettings()
    memory: MemorySettings = MemorySettings()
    data: DataSettings = DataSettings()
    providers: dict[str, ProviderConfig]
    models: dict[Capability, dict[str, ModelRoute]]

    @model_validator(mode="after")
    def _check_routes(self) -> Self:
        if "default" not in self.models.get(Capability.LLM, {}):
            raise ValueError("models.llm.default is required")
        for capability, routes in self.models.items():
            for route_name, route in routes.items():
                if route.provider not in self.providers:
                    raise ValueError(
                        f"models.{capability}.{route_name} uses unknown provider "
                        f"'{route.provider}' (known: {sorted(self.providers)})"
                    )
        return self


def load_settings(path: Path | str | None = None) -> Settings:
    path = Path(path or os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    try:
        raw = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc
    try:
        return Settings.model_validate(_expand_env(raw))
    except ValueError as exc:  # pydantic.ValidationError is a ValueError
        raise ConfigError(f"invalid config {path}: {exc}") from exc


def _expand_env(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _expand_env(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand_env(item) for item in value]
    if isinstance(value, str):
        return _ENV_REF.sub(_env_value, value)
    return value


def _env_value(match: re.Match[str]) -> str:
    name, default = match.group(1), match.group(2)
    # Like the shell's ${VAR:-default}: an empty variable counts as unset.
    value = os.environ.get(name) or default
    if value is None:
        raise ConfigError(f"environment variable {name} is not set (referenced in config)")
    return value
