"""Direct access to the tools and the draft outbox, for the web console and scripts."""

import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from autonomous_merchant_ai.api.deps import Services, get_services
from autonomous_merchant_ai.api.schemas import DraftInfo, ToolRunReply, ToolRunRequest
from autonomous_merchant_ai.providers.types import ToolCall

router = APIRouter(prefix="/v1", tags=["shop"])

ServicesDep = Annotated[Services, Depends(get_services)]


@router.post("/tools/{name}")
async def run_tool(name: str, body: ToolRunRequest, services: ServicesDep) -> ToolRunReply:
    """Run one tool with the same validation the agent's calls get.

    Bad arguments are not an HTTP error: they come back as a result with `is_error`,
    exactly as the model would see them.
    """
    if name not in services.tools:
        raise HTTPException(status_code=404, detail=f"unknown tool '{name}'")
    call = ToolCall(id="http", name=name, arguments=json.dumps(body.arguments))
    result = await services.tools.execute(call, services.tool_context)
    return ToolRunReply(name=name, content=result.content, is_error=result.is_error)


@router.get("/drafts")
async def drafts(
    services: ServicesDep, limit: Annotated[int, Query(ge=1, le=100)] = 50
) -> list[DraftInfo]:
    """Customer messages the assistant saved, newest first. None of them were sent."""
    repo = services.tool_context.repo
    found = await repo.message_drafts(limit)
    customers = {cid: await repo.get_customer(cid) for cid in {d.customer_id for d in found}}
    return [
        DraftInfo(
            **draft.model_dump(),
            customer_name=customer.name if customer else draft.customer_id,
            customer_email=customer.email if customer else "",
        )
        for draft in found
        for customer in [customers[draft.customer_id]]
    ]
