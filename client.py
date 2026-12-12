"""Smoke-test client: sends one chat message to BountyScout and prints the reply.

Usage: BOUNTYSCOUT_ADDRESS=agent1q... python client.py "free web3 programs"
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from uagents import Agent, Context
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)
from uagents import Protocol

load_dotenv(Path(__file__).with_name(".env"))

TARGET = os.environ.get("BOUNTYSCOUT_ADDRESS", "")
QUERY = sys.argv[1] if len(sys.argv) > 1 else "show me free web3 programs"
if not TARGET:
    raise SystemExit("Set BOUNTYSCOUT_ADDRESS to the agent1q... address printed by agent.py")

client = Agent(
    name="BountyScoutClient",
    seed=os.environ.get("BOUNTYSCOUT_CLIENT_SEED", "bountyscout smoke test client seed"),
    port=8002,
    mailbox=False,
)
protocol = Protocol(spec=chat_protocol_spec)


@client.on_event("startup")
async def ask(ctx: Context):
    await ctx.send(
        TARGET,
        ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=QUERY)],
        ),
    )
    ctx.logger.info(f"Sent query to {TARGET}: {QUERY}")


@protocol.on_message(ChatMessage)
async def on_reply(ctx: Context, sender: str, msg: ChatMessage):
    text = "".join(
        item.text for item in msg.content if isinstance(item, TextContent)
    )
    print(f"\nBountyScout replied:\n{text}\n")


@protocol.on_message(ChatAcknowledgement)
async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info(f"Ack from {sender}")


client.include(protocol)

if __name__ == "__main__":
    client.run()
