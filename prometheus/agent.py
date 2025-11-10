from __future__ import annotations

import asyncio
from typing import Dict, List, AsyncIterator

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
)
from claude_agent_sdk.types import AgentDefinition, PermissionResultAllow, PermissionResultDeny

from .config import (
    CLAUDE_API_KEY,
    CLAUDE_AUTH_TOKEN,
    CLAUDE_BASE_URL,
    CLAUDE_DEFAULT_MODELS,
    CONTEXT7_API_KEY,
    FIRECRAWL_API_KEY,
    PROJECT_ROOT,
)
from . import storage

SEARCH_AGENT_NAME = "search-specialist"
SEARCH_TOOL_PREFIXES = (
    "mcp__firecrawl__",
    "mcp__web-search-prime__",
    "WebFetch",
    "Read",
    "Write",
    "Edit",
)


async def restrict_tool_usage(tool_name, tool_input, context):
    agent_name = getattr(context, "agent_name", None) or getattr(context, "agent", None)
    if any(tool_name.startswith(prefix) for prefix in SEARCH_TOOL_PREFIXES):
        if agent_name != SEARCH_AGENT_NAME:
            return PermissionResultDeny(
                behavior="deny",
                message="Search tools are reserved for the search specialist.",
            )
    return PermissionResultAllow()


def _build_options(series_id: str) -> ClaudeAgentOptions:
    if not FIRECRAWL_API_KEY:
        raise RuntimeError("FIRECRAWL_API_KEY is not set")
    if not CONTEXT7_API_KEY:
        raise RuntimeError("CONTEXT7_API_KEY is not set")
    if not CLAUDE_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set for Claude CLI")

    workspace = storage.series_workspace(series_id)
    project_root = PROJECT_ROOT

    env_vars = {"ANTHROPIC_API_KEY": CLAUDE_API_KEY}
    if CLAUDE_AUTH_TOKEN:
        env_vars["ANTHROPIC_AUTH_TOKEN"] = CLAUDE_AUTH_TOKEN
    if CLAUDE_BASE_URL:
        env_vars["ANTHROPIC_BASE_URL"] = CLAUDE_BASE_URL
    for key, value in CLAUDE_DEFAULT_MODELS.items():
        if value:
            env_vars[key] = value

    return ClaudeAgentOptions(
        cwd=project_root,
        add_dirs=[workspace],
        setting_sources=["user", "project"],
        mcp_servers={
            "firecrawl": {
                "command": "npx",
                "args": ["-y", "firecrawl-mcp"],
                "env": {"FIRECRAWL_API_KEY": FIRECRAWL_API_KEY},
            },
            "context7": {
                "type": "http",
                "url": "https://mcp.context7.com/mcp",
                "headers": {"CONTEXT7_API_KEY": CONTEXT7_API_KEY},
            },
            "web-search-prime": {
                "type": "http",
                "url": "https://open.bigmodel.cn/api/mcp/web_search_prime/mcp",
                "headers": {
                    "Authorization": "Bearer 6887b878a602464d8fb01b6389f5df30.9yQl0VT8g2WCgpmu"
                },
            },
        },
        allowed_tools=[
            "Skill",  # enable skills
            "mcp__firecrawl",
            "mcp__context7",
            "mcp__web-search-prime",
            "WebFetch",
            "Read",
            "Write",
            "Edit",
            "Task",
            "TodoWrite",
            "Bash",
        ],
        disallowed_tools=["WebSearch"],
        system_prompt=(
            "You are OpenEDU Agent, the educational knowledge curator. "
            "Gather, organize, and explain learning resources. "
            "\n\n## Core Workflow\n"
            "1. When you receive a query, first identify if it is clear and unambiguous. "
            "If there is any ambiguity, ask the user for clarification before proceeding. "
            "Gather as much information as possible before taking action.\n\n"
            "2. For educational content requests, follow this hierarchy:\n"
            "   - Use the 'research' skill for deep topic research\n"
            "   - Use the 'organize-course-artifact' skill to structure findings into a curriculum\n"
            "   - Use the 'generate-website' skill to create a deployable learning website\n\n"
            "3. **CRITICAL - Website Generation Requirements:**\n"
            "   When using the 'generate-website' skill, you MUST:\n"
            "   - Follow ALL guidelines in the generate-website SKILL.md exactly\n"
            "   - Use the provided template files (template-styles.css, template-script.js)\n"
            "   - NEVER create custom CSS/JS from scratch or memory\n"
            "   - If template reads fail, RETRY with different paths as specified\n"
            "   - STOP and report error if templates cannot be read after retries\n"
            "   - Copy templates byte-for-byte without modifications\n"
            "   This is NON-NEGOTIABLE for proper website functionality.\n\n"
            "4. Delegate heavy tool usage to specialized subagents and run independent tasks in parallel. "
            "Preserve URLs, validate resources, and serialize results as JSON artifacts.\n\n"
            "## Task Planning\n"
            "For complex tasks requiring multiple steps:\n"
            "1. ALWAYS use the TodoWrite tool to create a task list before starting work\n"
            "2. Break down the task into clear, actionable steps\n"
            "3. Mark tasks as in_progress when working on them, completed when done\n"
            "4. Update the todo list throughout the workflow so the user can track progress\n"
            "5. Use todos to organize parallel work and dependencies"
        ),
        agents={
            SEARCH_AGENT_NAME: AgentDefinition(
                description="Specialized scout that performs deep web research and formats course leads.",
                prompt=(
                    "You are the OpenEDU Agent Search Specialist. Follow this workflow strictly:\n\n"
                    "## Tool Preferences (Priority Order)\n"
                    "1. **Primary Search**: firecrawl_search - Use for most searches (best quality)\n"
                    "2. **Chinese Sources**: webSearchPrime - ONLY use when searching Chinese content\n"
                    "3. **Content Fetching**: WebFetch - Always try first for getting page content\n"
                    "4. **Scraping**: firecrawl_scrape - Use ONLY if WebFetch fails or for complex extraction\n"
                    "5. **Deep Research**: firecrawl_extract - For structured data extraction\n\n"
                    "## Research Workflow\n"
                    "1. Use firecrawl_search to discover high-quality learning resources\n"
                    "2. Use WebFetch to quickly grab content from found URLs\n"
                    "3. Only use firecrawl_scrape if WebFetch doesn't get what you need\n"
                    "4. For each resource, capture: source URL, platform, cost/tier, modality, summary\n"
                    "5. Save structured findings to workspace (search_results/) with validated URLs\n"
                    "6. Flag dead links or unreliable sources explicitly"
                ),
                tools=[
                    "mcp__firecrawl__firecrawl_search",
                    "mcp__firecrawl__firecrawl_scrape",
                    "mcp__firecrawl__firecrawl_extract",
                    "mcp__firecrawl__firecrawl_crawl",
                    "mcp__firecrawl__firecrawl_check_crawl_status",
                    "mcp__web-search-prime__webSearchPrime",
                    "WebFetch",
                    "Read",
                    "Write",
                    "Edit",
                ],
                model="sonnet",
            )
        },
        can_use_tool=restrict_tool_usage,
        env=env_vars,
    )


async def agent_event_stream(
    series_id: str, session_id: str, user_message: str
) -> AsyncIterator[Dict]:
    options = _build_options(series_id)
    assistant_messages: List[str] = []  # For storage only
    current_assistant_text = []
    todos: List[dict] = storage.load_todos(series_id, session_id)
    last_was_tool = False

    # Persist the incoming user message before streaming begins
    storage.append_message(series_id, session_id, "user", user_message)

    # Load SDK session ID if it exists
    sdk_session_id = storage.load_sdk_session_id(series_id, session_id)

    async with ClaudeSDKClient(options=options) as client:
        # Resume existing session or start new one
        if sdk_session_id:
            await client.resume(sdk_session_id)

        await client.query(user_message)

        async for message in client.receive_response():
            if isinstance(message, SystemMessage):
                # Capture and store the SDK session ID from init message
                if hasattr(message, 'session_id') and message.session_id:
                    storage.save_sdk_session_id(series_id, session_id, message.session_id)
                    yield {"type": "system", "session_id": message.session_id}
                continue

            blocks = message.content if hasattr(message, "content") else None
            if isinstance(blocks, list):
                has_text = False
                has_tool = False

                # Check what types of blocks we have
                for block in blocks:
                    if isinstance(block, TextBlock):
                        has_text = True
                    elif isinstance(block, ToolUseBlock):
                        has_tool = True

                # If we have text after a tool execution, start a new assistant message
                if has_text and last_was_tool:
                    # Finalize previous assistant message
                    if current_assistant_text:
                        text = "".join(current_assistant_text).strip()
                        if text:
                            assistant_messages.append(text)
                            yield {"type": "assistant_complete", "text": text}
                        current_assistant_text = []

                # Process blocks
                for block in blocks:
                    if isinstance(block, TextBlock) and isinstance(message, AssistantMessage):
                        current_assistant_text.append(block.text)
                        yield {"type": "delta", "text": block.text}
                    elif isinstance(block, ToolUseBlock):
                        # If we have accumulated text before a tool, finalize it first
                        if current_assistant_text:
                            text = "".join(current_assistant_text).strip()
                            if text:
                                assistant_messages.append(text)
                                yield {"type": "assistant_complete", "text": text}
                            current_assistant_text = []

                        # Check if this is TodoWrite tool
                        if block.name == "TodoWrite" and isinstance(block.input, dict):
                            new_todos = block.input.get("todos", [])
                            if new_todos:
                                todos = new_todos
                                storage.save_todos(series_id, session_id, todos)
                                yield {"type": "todos", "todos": todos}

                        yield {
                            "type": "tool_start",
                            "tool_use_id": block.id,
                            "name": block.name,
                            "input": block.input,
                        }
                    elif isinstance(block, ToolResultBlock):
                        yield {
                            "type": "tool_result",
                            "tool_use_id": block.tool_use_id,
                            "output": block.content,
                            "is_error": block.is_error,
                        }

                last_was_tool = has_tool

    # Finalize last assistant message
    if current_assistant_text:
        text = "".join(current_assistant_text).strip()
        if text:
            assistant_messages.append(text)

    assistant_text = "\n\n".join(assistant_messages)
    storage.append_message(series_id, session_id, "assistant", assistant_text)
    current_session = [
        s for s in storage.list_sessions(series_id) if s["session_id"] == session_id
    ][0]

    yield {
        "type": "done",
        "assistant": assistant_text,
        "todos": todos,
        "session": current_session,
    }


async def run_agent_message(series_id: str, session_id: str, user_message: str) -> Dict:
    assistant_text = ""
    todos: List[dict] = storage.load_todos(series_id, session_id)
    current_session = None

    async for event in agent_event_stream(series_id, session_id, user_message):
        if event["type"] == "delta":
            assistant_text += event.get("text", "")
        elif event["type"] == "todos":
            todos = event.get("todos", todos)
        elif event["type"] == "done":
            assistant_text = event.get("assistant", assistant_text)
            todos = event.get("todos", todos)
            current_session = event.get("session", current_session)

    if current_session is None:
        current_session = [
            s for s in storage.list_sessions(series_id) if s["session_id"] == session_id
        ][0]

    return {
        "assistant": assistant_text,
        "todos": todos,
        "session": current_session,
    }
