import os
from pathlib import Path

from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
)
from mcp import StdioServerParameters



folder = Path(__file__).parent.joinpath("files").resolve()
folder.mkdir(exist_ok=True)


root_agent = Agent(
    name="file_system_agent",
    model="gemini-3.5-flash",
    instruction=f"""
You have access to filesystem .
Use their tools to manage local files .
Local files are located in {folder}. Use absolute paths for filesystem operations.
""",
    tools=[
        # Read files from the local machine.
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="npx",
                    args=[
                        "-y",
                        "@modelcontextprotocol/server-filesystem",
                        str(folder),
                    ],
                )
            )
        ),

    ]
)