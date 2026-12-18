import os
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

load_dotenv()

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
    instruction="Help customers find products using the available tools. Never invent product information.",
    tools=[
        McpToolset(
            connection_params=StreamableHTTPConnectionParams(
                url=MCP_SERVER_URL
            )
        )
    ]
)