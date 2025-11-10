#!/usr/bin/env python3
"""
Interactive CLI for OpenEDU - Educational Knowledge Curator

A beautiful command-line interface with real-time streaming,
todo list display, and multi-round conversations.

Uses Rich for beautiful terminal output without TUI complexity.
"""

import asyncio
import sys
from datetime import datetime
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.live import Live
from rich.markdown import Markdown
from rich.table import Table
from rich.text import Text
from rich.layout import Layout

from openedu_agent.agent import agent_event_stream
from openedu_agent import storage
from claude_agent_sdk import ClaudeSDKClient


console = Console()


class OpenEDUSession:
    """Manages a OpenEDU CLI session with persistent state"""

    def __init__(self):
        self.series_id: Optional[str] = None
        self.session_id: Optional[str] = None
        self.client: Optional[ClaudeSDKClient] = None
        self.todos: list = []
        self.message_count = 0

    def create_session(self):
        """Create or load a session"""
        # Create or get default series
        try:
            series_info = storage.get_series("default")
            self.series_id = "default"
        except FileNotFoundError:
            series_info = storage.create_series("default", "Default CLI series")
            self.series_id = series_info["series_id"]

        # Create new session
        session_info = storage.create_session(
            self.series_id,
            f"CLI Session {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        self.session_id = session_info["session_id"]

        # Load existing todos
        self.todos = storage.load_todos(self.series_id, self.session_id)

    def render_todos(self) -> Table:
        """Render todos as a Rich table"""
        table = Table(title="📝 Tasks", show_header=True, header_style="bold magenta")
        table.add_column("Status", style="dim", width=8)
        table.add_column("Task", style="white")

        if not self.todos:
            table.add_row("", "[dim]No tasks yet[/dim]")
            return table

        for todo in self.todos[:10]:  # Show first 10
            status = todo.get("status", "pending")
            content = todo.get("content", "")

            if status == "completed":
                emoji = "✅"
                style = "dim green"
            elif status == "in_progress":
                emoji = "🔄"
                style = "yellow"
            else:
                emoji = "⏳"
                style = "white"

            table.add_row(emoji, f"[{style}]{content}[/{style}]")

        if len(self.todos) > 10:
            table.add_row("", f"[dim]... and {len(self.todos) - 10} more[/dim]")

        return table


async def stream_agent_response(session: OpenEDUSession, user_message: str):
    """Stream agent response with live updates"""
    # Prepare for streaming
    accumulated_text = ""
    active_tools = {}  # Track tools by ID
    completed_tools = []  # List of completed tool names

    def create_display():
        """Create the display layout with todos and response"""
        layout = Layout()

        # Split into top (todos) and bottom (response)
        layout.split_column(
            Layout(name="todos", size=8),
            Layout(name="response")
        )

        # Add todos table at top
        layout["todos"].update(session.render_todos())

        # Add response panel at bottom
        content = Markdown(accumulated_text or "_Thinking..._")

        # Add tool badges if any completed
        if completed_tools:
            tools_text = Text("\n\n🔧 Tools used: ", style="dim")
            for i, tool in enumerate(completed_tools[-10:]):  # Show last 10
                # Shorten tool name
                short_name = tool.replace("mcp__", "").replace("__", ":")
                if len(short_name) > 20:
                    short_name = short_name[:17] + "..."

                # Color based on tool type
                if "search" in tool.lower() or "fetch" in tool.lower():
                    color = "cyan"
                elif "write" in tool.lower() or "edit" in tool.lower():
                    color = "yellow"
                elif "read" in tool.lower():
                    color = "blue"
                else:
                    color = "green"

                tools_text.append(f"[{short_name}]", style=f"bold {color}")
                if i < len(completed_tools[-10:]) - 1:
                    tools_text.append(" ", style="dim")

            response_content = Text.from_markup("")
            response_content.append_text(tools_text)
            response_content.append("\n\n")
            response_content.append_text(Text.from_ansi(console.render_str(content)))
            layout["response"].update(Panel(response_content, title="🤖 Assistant", border_style="blue"))
        else:
            layout["response"].update(Panel(content, title="🤖 Assistant", border_style="blue"))

        return layout

    # Create a live display for real-time updates
    with Live(create_display(), console=console, refresh_per_second=4) as live:
        try:
            async for event in agent_event_stream(
                series_id=session.series_id,
                session_id=session.session_id,
                user_message=user_message
            ):
                if event["type"] == "delta":
                    # Accumulate text content
                    accumulated_text += event.get("text", "")
                    live.update(create_display())

                elif event["type"] == "tool_start":
                    tool_name = event.get("name", "unknown")
                    tool_use_id = event.get("tool_use_id", "")

                    # Store active tool
                    active_tools[tool_use_id] = tool_name
                    live.update(create_display())

                elif event["type"] == "tool_result":
                    tool_use_id = event.get("tool_use_id", "")
                    tool_name = active_tools.get(tool_use_id, "unknown")
                    is_error = event.get("is_error", False)

                    # Add to completed tools list
                    if not is_error and tool_name != "unknown":
                        completed_tools.append(tool_name)

                    # Remove from active
                    active_tools.pop(tool_use_id, None)
                    live.update(create_display())

                elif event["type"] == "todos":
                    # Update todos
                    session.todos = event.get("todos", [])
                    live.update(create_display())
                    storage.save_todos(session.series_id, session.session_id, session.todos)

                elif event["type"] == "completed":
                    # Save final accumulated text
                    if accumulated_text:
                        storage.append_message(
                            session.series_id,
                            session.session_id,
                            "assistant",
                            accumulated_text
                        )
                    break

        except KeyboardInterrupt:
            console.print("\n[yellow]⏸️  Interrupted by user. Session state preserved.[/yellow]")
            if accumulated_text:
                storage.append_message(
                    session.series_id,
                    session.session_id,
                    "assistant",
                    accumulated_text + "\n\n[Interrupted]"
                )
        except Exception as e:
            console.print(f"\n[red]❌ Error: {e}[/red]")


def show_welcome():
    """Show welcome banner"""
    console.clear()

    welcome = Panel.fit(
        "[bold cyan]🔥 OpenEDU[/bold cyan]\n"
        "[dim]Educational Knowledge Curator[/dim]\n\n"
        "[yellow]Commands:[/yellow]\n"
        "  /todos  - Show todo list\n"
        "  /clear  - Clear screen\n"
        "  /quit   - Exit\n"
        "  Ctrl+C  - Interrupt current response",
        border_style="bright_blue",
        padding=(1, 2)
    )

    console.print(welcome)
    console.print()


def main():
    """Main CLI loop"""
    show_welcome()

    # Create session
    session = OpenEDUSession()
    session.create_session()

    console.print(f"[dim]Session: {session.session_id}[/dim]\n")

    while True:
        try:
            # Get user input
            console.print()
            user_input = console.input("[bold green]You:[/bold green] ").strip()

            if not user_input:
                continue

            # Handle commands
            if user_input.startswith("/"):
                cmd = user_input.lower().strip()

                if cmd == "/quit" or cmd == "/exit":
                    console.print("[yellow]👋 Goodbye![/yellow]")
                    break

                elif cmd == "/clear":
                    show_welcome()
                    continue

                elif cmd == "/todos":
                    if session.todos:
                        console.print(session.render_todos())
                    else:
                        console.print("[dim]No tasks yet[/dim]")
                    continue

                else:
                    console.print(f"[red]Unknown command: {cmd}[/red]")
                    continue

            # Stream agent response
            console.print()
            asyncio.run(stream_agent_response(session, user_input))
            console.print()

        except KeyboardInterrupt:
            console.print("\n[yellow]Use /quit to exit[/yellow]")
            continue
        except EOFError:
            console.print("\n[yellow]👋 Goodbye![/yellow]")
            break


def run():
    """Entry point for the CLI"""
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]👋 Goodbye![/yellow]")
        sys.exit(0)


if __name__ == "__main__":
    run()
