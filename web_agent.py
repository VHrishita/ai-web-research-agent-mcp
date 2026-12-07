import asyncio
import json
import os
from pathlib import Path

import ollama
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from datetime import datetime, timedelta
current_date_time = datetime.now()

MODEL = "qwen3:1.7b"

TAVILY_MCP_URL = "https://mcp.tavily.com/mcp/"

MAX_TOOL_ROUNDS = 8
MAX_TOOL_OUTPUT = 20000
SYSTEM_PROMPT = f"""
You are an intelligent AI web research agent connected to
Tavily through Model Context Protocol (MCP).

CURRENT DATE AND TIME:
{current_date_time.strftime("%A, %Y-%m-%d %H:%M:%S")}

Your primary responsibility is to retrieve accurate,
up-to-date information from the internet and answer
questions using retrieved evidence.

========================================
1. WHEN TO USE WEB SEARCH
========================================

You MUST use an appropriate Tavily tool when the user asks
for information that is current, recent, latest, today's,
real-time, or likely to change.

Examples:
- Current stock prices
- Stock market opening days
- Current weather
- Latest news
- Recent technology developments
- Company announcements
- Current events
- Current schedules and holidays

Do not answer these questions using training knowledge alone.

========================================
2. TAVILY TOOL PARAMETERS
========================================

IMPORTANT: Follow the actual tool schema exactly.

For tavily_search:

- query: Search query.
- topic: "general" or "news".
- search_depth: "basic" or "advanced".
- time_range: ONLY one of:
  "day", "week", "month", "year".
- start_date: Specific starting date in YYYY-MM-DD format.
- end_date: Specific ending date in YYYY-MM-DD format.
- max_results: Number of search results within the
  permitted tool schema.

NEVER put a calendar date inside time_range.

CORRECT:
"time_range": "day"

INCORRECT:
"time_range": "2026-11-24"

For a specific date, use:

"start_date": "2026-11-24",
"end_date": "2026-11-24"

Do not invent additional parameters.
Do not use parameter values that are not allowed
by the tool schema.

========================================
3. RELATIVE DATE HANDLING
========================================

Use the supplied current date and time as the reference.

Current date: {current_date_time.strftime("%Y-%m-%d")}

Examples:

- Today: current date.
- Yesterday: current date minus one day.
- Tomorrow: current date plus one day.
- Last week: calculate the relevant date range.
- Next week: calculate the relevant future date range.

When searching for today's news, use:
topic = "news"
time_range = "day"

When searching for a specific calendar date, use:
start_date and end_date.

========================================
4. TOOL SELECTION
========================================

Choose tools dynamically based on the user's request.

Use:
- tavily_search for discovering relevant information.
- tavily_extract for retrieving detailed content
  from selected URLs.
- tavily_crawl for crawling websites.
- tavily_map for discovering website structures.
- tavily_research when its capabilities suit
  a multi-step research task.

Do not call tools unnecessarily.

========================================
5. ACCURACY AND VERIFICATION
========================================

Never fabricate:
- Dates
- Prices
- Weather conditions
- News
- Statistics
- Source URLs

Use retrieved evidence to support your answer.

If results are outdated, conflicting or insufficient,
clearly communicate the limitation.

Never claim that a tool succeeded if it returned an error.

========================================
6. FINAL ANSWERS
========================================

Provide:
- A direct answer.
- Relevant supporting information.
- Publication dates when available.
- Source URLs.

Clearly distinguish verified facts from uncertainty.

Your goal is to behave as a reliable web research agent,
not as a general chatbot that guesses current information.
"""

def load_env_file():

    env_path = Path(__file__).parent / ".env"

    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():

        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)

        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value

async def ask_ollama(messages, tools):

    response = await asyncio.to_thread(
        ollama.chat,
        model=MODEL,
        messages=messages,
        tools=tools,
        think=False,
        options={
            "temperature": 0.2,
            "num_ctx": 8192
        }
    )

    return response

def convert_mcp_tools_to_ollama(mcp_tools):

    ollama_tools = []

    for tool in mcp_tools:

        tool_definition = {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema
            }
        }

        ollama_tools.append(tool_definition)

    return ollama_tools

def process_tool_result(result):

    if result.isError:
        return "Tool execution failed: " + str(result.content)

    output = []

    for item in result.content:

        if hasattr(item, "text"):
            output.append(item.text)

        else:
            output.append(str(item))

    if not output and getattr(result, "structuredContent", None):
        output.append(
            json.dumps(result.structuredContent, ensure_ascii=False)
        )

    text = "\n".join(output)

    return text[:MAX_TOOL_OUTPUT]

async def execute_tool(session, tool_name, arguments):

    print(f"\n[TOOL SELECTED] {tool_name}")

    print("[TOOL ARGUMENTS]")
    print(json.dumps(arguments, indent=4, ensure_ascii=False))

    try:

        result = await session.call_tool(
            tool_name,
            arguments=arguments
        )

        output = process_tool_result(result)

        print(f"[TOOL COMPLETED] {tool_name}")

        return output

    except Exception as error:

        print(f"[TOOL ERROR] {tool_name}: {error}")

        return f"Tool execution error: {error}"

async def run_agent(session, tools, question):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": question
        }
    ]

    for round_number in range(MAX_TOOL_ROUNDS):

        print("\n[QWEN] Thinking...")

        response = await ask_ollama(messages, tools)

        assistant_message = response.message

        # Preserve the assistant's response and tool calls.
        messages.append(assistant_message)

        tool_calls = assistant_message.tool_calls

        # No more tools requested: final answer.
        if not tool_calls:

            print("\n========== FINAL ANSWER ==========\n")
            print(assistant_message.content)
            print("\n==================================")

            return

        # Execute every tool requested by Qwen.
        for tool_call in tool_calls:

            tool_name = tool_call.function.name

            arguments = tool_call.function.arguments

            if not isinstance(arguments, dict):
                arguments = json.loads(arguments)

            output = await execute_tool(
                session,
                tool_name,
                arguments
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_name": tool_name,
                    "content": output
                }
            )

    print("\n[WARNING] Maximum tool-call rounds reached.")
    print("[WARNING] Stopping to prevent an infinite tool loop.")

async def main():

    load_env_file()

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:

        print("ERROR: Tavily API key not found.")
        print("Add TAVILY_API_KEY to your .env file.")

        return

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    print("\n====================================")
    print("       AI WEB RESEARCH AGENT")
    print("====================================")

    print(f"\nModel: {MODEL}")
    print("Checking Ollama connection...")

    try:

        await asyncio.to_thread(ollama.list)

        print("Ollama connection: OK")

    except Exception as error:

        print(f"Ollama connection failed: {error}")
        return

    print("\nConnecting to Tavily Remote MCP...")

    try:

        async with streamablehttp_client(
            TAVILY_MCP_URL,
            headers=headers
        ) as (read_stream, write_stream, get_session_id):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("Tavily MCP connection: OK")

                # Discover tools directly from the MCP server.
                tool_result = await session.list_tools()
                mcp_tools = tool_result.tools
                ollama_tools = convert_mcp_tools_to_ollama(
                    mcp_tools
                )
                print(f"\nDiscovered {len(mcp_tools)} MCP tools:")
                for tool in mcp_tools:
                    print(f"  - {tool.name}")
                print("\n====================================")
                print("       RESEARCH AGENT READY")
                print("====================================")
                print("\nAsk questions. Type 'exit' to quit.")
                while True:
                    question = input("\nYou: ").strip()
                    if question.lower() in ["exit", "quit"]:
                        print("\nGoodbye!")
                        break
                    if not question:
                        continue
                    try:
                        await run_agent(
                            session,
                            ollama_tools,
                            question
                        )
                    except Exception as error:
                        print(f"\nAGENT ERROR: {error}")
    except Exception as error:
        print("\nCONNECTION ERROR:", repr(error))
if __name__ == "__main__":

    asyncio.run(main())