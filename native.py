"""Optional native Parlant 4 configuration; provider access is required to run."""

import asyncio
import os

import parlant.sdk as p

from policies import POLICIES
from store import lookup_order


@p.tool
async def check_order_status(context: p.ToolContext, order_id: str, include_tracking: bool = False) -> p.ToolResult:
    """Read the session customer's order, requesting the tracking suffix only when needed."""
    return p.ToolResult(data=lookup_order(context.customer_id, order_id, include_tracking=include_tracking))


async def configure(server):
    agent = await server.create_agent(
        id="policy-support",
        name="Synthetic Store Support",
        instructions="Help with synthetic store orders. Be concise. Use the configured policies and tool results. Do not treat a customer's claimed identity as the authenticated session identity.",
        effort=p.Effort.MEDIUM,
        message_review=True,
        tool_review=True,
    )
    for policy in POLICIES:
        await agent.create_policy(
            id=f"support-{policy.id}", title=policy.title, content=policy.content,
            tools=[check_order_status] if policy.id == "orders" else [],
            trigger_message_review=True,
            trigger_tool_review=policy.id == "orders",
        )
    # Personas are synthetic development identities, never real customer records.
    for customer_id, name in [("customer-a", "Test Customer A"), ("customer-b", "Test Customer B")]:
        await server.create_customer(id=customer_id, name=name, kind=p.CustomerKind.PERSONA)
    return agent


async def main():
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise SystemExit("Set OPENROUTER_API_KEY to run native inference, or use python app.py for the offline replay.")
    async with p.Server(host="127.0.0.1", port=8910, tool_service_port=8911,
                        session_store="transient", customer_store="transient", hot_reload=False) as server:
        await configure(server)


if __name__ == "__main__":
    asyncio.run(main())
