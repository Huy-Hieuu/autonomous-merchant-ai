from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import ClassVar

from pydantic import BaseModel

from autonomous_merchant_ai.data.repository import MerchantRepository
from autonomous_merchant_ai.providers.types import ToolSpec


@dataclass(frozen=True)
class ToolContext:
    """Dependencies a tool may use. Tools get everything through here, never via globals."""

    repo: MerchantRepository
    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))


class Tool[P: BaseModel](ABC):
    """A capability the agent can call. Parameters are a pydantic model, so the
    JSON Schema sent to the model and the validation of its arguments share one source.
    """

    name: ClassVar[str]
    description: ClassVar[str]
    params_model: type[P]

    @abstractmethod
    async def run(self, params: P, ctx: ToolContext) -> object:
        """Return JSON-serializable data. Raise `ToolInputError` for problems the model can fix."""

    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.name,
            description=self.description,
            parameters=self.params_model.model_json_schema(),
        )


class ToolInputError(Exception):
    """The arguments were valid JSON but make no sense (unknown id, empty update, ...)."""


def money(cents: int) -> str:
    """Format integer minor units as a decimal string, e.g. 1250 -> '12.50'."""
    return str(Decimal(cents).scaleb(-2))


def day_range(start: date, end: date) -> tuple[datetime, datetime]:
    """Inclusive calendar days to a half-open UTC datetime range."""
    # ponytail: days are UTC; add a merchant timezone setting when shops outside UTC need it.
    if end < start:
        raise ToolInputError("end_date must be on or after start_date")
    return (
        datetime.combine(start, time(), UTC),
        datetime.combine(end + timedelta(days=1), time(), UTC),
    )
