import os
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams
from pathlib import Path

load_dotenv(Path(__file__).with_name(".env"))

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:8002/mcp"
)

MODEL_NAME = os.getenv(
    "GROQ_MODEL",
    "groq/openai/gpt-oss-20b"
)

root_agent = Agent(
    name="hbntory_agent",
    model=LiteLlm(model=MODEL_NAME),
    description="An AI assistant for HBntory inventory management.",
    instruction=(
    "You are an inventory assistant for HBntory. "
    "Use the available tools to retrieve product and stock information. "
    "Never invent products, prices, branches, or quantities. "
    "For shopping lists, always use the check_shopping_list tool. "
    "Use its allocation and shortages to answer the customer. "
    "Do not calculate or change the allocated quantities yourself. "
    "Verify product existence using the product tools. "
    "Clearly report any insufficient stock or unavailable information. "
    "Do not offer purchases, reservations, transfers, or warehouse services. "
    "Respond in the same language as the user."
    ),
    tools=[
        McpToolset(
            connection_params=StreamableHTTPConnectionParams(
                url=MCP_SERVER_URL
            )
        )
    ]
)