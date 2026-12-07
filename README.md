# AI Web Research Agent using MCP

An AI-powered command-line web research agent that answers user questions using internet search and research tools. It integrates **Qwen3 1.7B** through **Ollama** with **Tavily Remote MCP** using the Model Context Protocol (MCP).

The application dynamically discovers available tools from the Tavily MCP server and allows the language model to select and execute tools based on the user's question.

## Features

- Natural-language research queries through a command-line interface.
- Local LLM inference using Qwen3 1.7B through Ollama.
- Remote MCP connectivity using Streamable HTTP.
- Dynamic discovery of tools exposed by Tavily MCP.
- Automatic conversion of MCP tool definitions into Ollama-compatible function schemas.
- LLM-driven tool selection and argument generation.
- Multi-round tool execution with a maximum of 8 rounds per question.
- Support for search, extraction, crawling, website mapping, and research tools when exposed by the connected MCP server.
- Tool execution logging, including selected tools and arguments.
- Tool output truncation to limit the amount of returned content.
- Environment-variable-based API key configuration.

## Architecture

```text
                  User Question
                        |
                        v
               Qwen3 1.7B (Ollama)
                        |
                        v
              Selects an MCP Tool
              and Generates Arguments
                        |
                        v
              Tavily Remote MCP
              (Streamable HTTP)
                        |
                        v
               Tool Execution
                        |
                        v
              Structured Tool Result
                        |
                        v
               Qwen3 1.7B (Ollama)
                        |
                More Tool Calls?
                   /       \
                 Yes        No
                  |          |
                  v          v
             Continue    Final Answer
             Tool Loop
```

The application uses an iterative agent loop:

1. The user submits a research question.
2. Qwen receives the question and the available MCP tool definitions.
3. Qwen selects an appropriate tool and generates its arguments.
4. The application executes the selected tool through the Tavily MCP session.
5. The returned result is added to the conversation.
6. Qwen can request additional tool calls or generate the final answer.

The loop is limited to a maximum of eight rounds to prevent indefinite tool execution.

## Technology Stack

- Python 3.11
- Qwen3 1.7B
- Ollama
- Model Context Protocol (MCP)
- Tavily Remote MCP
- Streamable HTTP
- `ollama` Python package
- `mcp` Python package
- `asyncio`

## Repository Structure

```text
ai-web-research-agent-mcp/
│
├── web_agent.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

The actual `.env` file is intentionally excluded from the repository because it contains the Tavily API key.

## Prerequisites

Install or configure the following:

1. Python 3.11
2. [Ollama](https://ollama.com/)
3. Qwen3 1.7B model
4. A Tavily account and API key
5. Internet connectivity for the remote MCP service

Pull the model:

```powershell
ollama pull qwen3:1.7b
```

Make sure Ollama is running before starting the application.

## Installation

Clone the repository:

```powershell
git clone <your-repository-url>
cd ai-web-research-agent-mcp
```

Create a virtual environment:

```powershell
py -3.11 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install the dependencies:

```powershell
pip install -r requirements.txt
```

## Configuration

Create a local `.env` file in the project root.

Use the following format:

```env
TAVILY_API_KEY=your_actual_tavily_api_key
```

Replace the placeholder with your own Tavily API key.

The application reads the key using its custom environment-file loader and sends it to the remote MCP endpoint through the HTTP Authorization header.

**Security:** Never upload `.env` or expose your API key in source code, screenshots, terminal recordings, or public repositories. The `.env.example` file is provided only as a configuration template.

## Running the Application

Ensure that:

- Ollama is running.
- The `qwen3:1.7b` model is available locally.
- The Tavily API key is correctly configured in `.env`.
- Internet connectivity is available.

Run:

```powershell
python web_agent.py
```

The application performs the following initialization steps:

1. Loads the Tavily API key.
2. Checks the Ollama connection.
3. Connects to Tavily Remote MCP.
4. Initializes the MCP session.
5. Discovers the tools exposed by the server.
6. Converts the discovered tool definitions into Ollama-compatible schemas.
7. Starts the interactive research session.

Enter a question when prompted.

Type `exit` or `quit` to terminate the application.

## MCP Tool Integration

The application connects to the Tavily Remote MCP endpoint:

```text
https://mcp.tavily.com/mcp/
```

It uses the MCP Python SDK's Streamable HTTP client to establish communication.

Available tools are discovered dynamically through:

```python
tool_result = await session.list_tools()
mcp_tools = tool_result.tools
```

The discovered tools are converted into Ollama-compatible function definitions and provided to the model.

The application can work with the following Tavily capabilities when they are available through the connected server:

- **Search:** Discover relevant web information.
- **Extract:** Retrieve detailed content from selected URLs.
- **Crawl:** Crawl website content.
- **Map:** Discover website structures.
- **Research:** Perform more extensive research tasks.

Tool availability and input parameters depend on the remote MCP server's currently exposed tool definitions.

The current implementation does not use a separate hardcoded tool allowlist. All tools discovered from the connected server are made available to the model.

## Agent Execution

The agent uses an iterative execution loop controlled by:

```python
MAX_TOOL_ROUNDS = 8
```

For each round:

1. The model processes the conversation and available tools.
2. If tool calls are requested, the application executes them through MCP.
3. Tool results are appended to the conversation.
4. The model receives the updated conversation.
5. The process continues until a final response is generated or the maximum number of rounds is reached.

Tool outputs are limited using:

```python
MAX_TOOL_OUTPUT = 20000
```

This limits the amount of tool-result text added to the conversation.

## Important Implementation Notes

- Qwen3 1.7B runs locally through Ollama.
- Web research and retrieval are performed through Tavily Remote MCP.
- The application does not independently implement a search engine.
- MCP tools are discovered dynamically rather than defined as a fixed list.
- The model selects tools and generates their arguments.
- Tool execution is performed asynchronously using the MCP client.
- The application allows up to eight tool-call rounds per question.
- Tool outputs are truncated to a maximum of 20,000 characters.
- The current date and time are captured when the Python application starts and included in the system prompt.
- The project currently provides a command-line interface and does not include a web UI.

## Privacy and Security

- Keep the Tavily API key in the local `.env` file.
- Never commit `.env` or other secret-containing files.
- Use `.env.example` as a configuration template.
- Do not expose API keys in screenshots or terminal output.
- Keep virtual environments, caches, and temporary files out of version control.
- Review internship and organizational intellectual-property and confidentiality requirements before publishing the repository.

## Acknowledgements

This project uses:

- [Ollama](https://ollama.com/)
- [Qwen](https://qwenlm.github.io/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Tavily](https://tavily.com/)

Refer to the respective projects for their documentation and licence terms.

## License

No open-source licence is included yet. Add a licence only after confirming that you have the right to publish and license this internship project.