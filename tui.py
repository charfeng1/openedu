"""
Interactive TUI for Prometheus - Educational Knowledge Curator
Uses Textual for a rich terminal interface with dedicated input field
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Dict, List

from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal, VerticalScroll
from textual.widgets import Header, Footer, Static, Input, Button, ListView, ListItem, Label
from textual.binding import Binding
from textual.reactive import reactive
from textual.screen import ModalScreen
from rich.markdown import Markdown
from rich.console import RenderableType
from rich.text import Text
from rich.panel import Panel

from openedu_agent.agent import agent_event_stream
from openedu_agent import storage
from claude_agent_sdk import ClaudeSDKClient


def summarize_tool_input(tool_name: str, tool_input) -> str:
    if isinstance(tool_input, dict):
        if tool_input.get("query"):
            return f"Searching for `{tool_input['query']}`"
        if tool_input.get("url"):
            return f"Working on {tool_input['url']}"
        if tool_input.get("path"):
            return f"Operating on {tool_input['path']}"
    return "Processing task with provided parameters."


def summarize_tool_output(tool_name: str, output, is_error: bool) -> str:
    if is_error:
        return "Encountered an error while executing."
    if isinstance(output, str):
        trimmed = output.strip()
        if len(trimmed) > 160:
            trimmed = trimmed[:157] + "..."
        return trimmed or "Completed successfully."
    return "Completed successfully."


class MessageWidget(Static):
    """A widget to display a single message"""

    def __init__(self, role: str, content: str, meta: Dict | None = None, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.content_text = content
        self.meta = meta or {}
        if role == "assistant":
            self.add_class("assistant")

    def render(self) -> RenderableType:
        if self.role == "user":
            return f"[bold cyan]You:[/bold cyan] {self.content_text}"
        if self.role == "assistant":
            return Markdown(f"**OpenEDU Agent:** {self.content_text}")
        if self.role == "tool":
            tool_name = self.meta.get("tool_name", "Tool")
            status = self.meta.get("status", "RUNNING")
            status_icon = {"RUNNING": "🔧", "DONE": "✅", "FAILED": "❌"}.get(status, "🔧")
            border_style = {"RUNNING": "yellow", "DONE": "green", "FAILED": "red"}.get(status, "yellow")
            title = f"{status_icon} {tool_name}"
            body = Markdown(self.content_text) if self.content_text else Text("(no details)")
            return Panel(body, title=title, border_style=border_style)
        return f"[dim]{self.content_text}[/dim]"


class TodoBar(Static):
    """Top bar for displaying todo list with progress tracking"""

    can_focus = False
    expanded = False
    todos = []

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.styles.height = 10 if self.expanded else 1

    def update_todos(self, todos: List[Dict]) -> None:
        """Update the todo list and refresh display"""
        self.todos = todos
        # Recalculate height if expanded
        if self.expanded:
            num_lines = min(len(self.todos), 8) + 2
            new_height = max(3, num_lines)
            self.styles.height = new_height
        self.refresh()

    def toggle_expanded(self) -> None:
        """Toggle between collapsed and expanded view"""
        self.expanded = not self.expanded
        # Adjust height based on number of tasks (header + tasks + overflow)
        if self.expanded:
            num_lines = min(len(self.todos), 8) + 2  # +2 for header and potential overflow
            new_height = max(3, num_lines)
        else:
            new_height = 1
        self.styles.height = new_height
        self.refresh()

    def render(self) -> RenderableType:
        if not self.todos:
            return "[dim]No tasks in progress[/dim]"

        completed_count = sum(1 for todo in self.todos if todo["status"] == "completed")
        total_count = len(self.todos)

        # Build the display
        lines = []

        # Header line
        progress_emoji = "✅" if completed_count == total_count else "📋"
        toggle_symbol = "▼" if self.expanded else "▶"
        lines.append(f"{progress_emoji} To Do: {completed_count}/{total_count} completed  [{toggle_symbol}]")

        if self.expanded:
            # Show all tasks in order with proper formatting
            max_display = 8  # Limit to prevent overflow
            for i, todo in enumerate(self.todos[:max_display]):
                status = todo.get("status", "pending")
                content = todo.get("content", "")

                # Truncate long task names
                if len(content) > 70:
                    content = content[:67] + "..."

                if status == "completed":
                    # Crossed off completed tasks
                    lines.append(f"✅ [dim strike]{content}[/dim strike]")
                elif status == "in_progress":
                    # Highlight current task
                    lines.append(f"🔄 [yellow]{content}[/yellow]")
                else:  # pending
                    lines.append(f"⏳ {content}")

            # Show overflow indicator
            if len(self.todos) > max_display:
                lines.append(f"[dim]... and {len(self.todos) - max_display} more[/dim]")

        return "\n".join(lines)


class MessagesContainer(Vertical):
    """Container for all messages with auto-scroll"""

    can_focus = True

    def add_message(self, role: str, content: str, meta: Dict | None = None) -> MessageWidget:
        """Add a new message and return the widget"""
        widget = MessageWidget(role, content, meta=meta)
        self.mount(widget)
        self.scroll_end(animate=False)
        return widget

    def update_last_message(self, content: str):
        """Update the last message's content"""
        if self.children:
            last = self.children[-1]
            if isinstance(last, MessageWidget):
                last.content_text = content
                last.refresh(layout=True)
                self.scroll_end(animate=False)


class SessionListScreen(ModalScreen):
    """Modal screen showing all sessions for switching/forking"""

    BINDINGS = [
        Binding("escape", "dismiss", "Close", show=True),
        Binding("enter", "select_session", "Switch", show=True),
        Binding("ctrl+f", "fork_session", "Fork", show=True),
    ]

    CSS = """
    SessionListScreen {
        align: center middle;
    }

    #session-dialog {
        width: 80;
        height: 24;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #session-list {
        height: 1fr;
        border: solid $primary-lighten-1;
        margin: 1 0;
    }

    .session-item {
        padding: 1;
        background: $surface;
        margin: 0 0 1 0;
    }

    .session-item-active {
        background: $primary-darken-1;
        text-style: bold;
    }

    .session-header {
        color: $text;
        text-style: bold;
    }

    .session-meta {
        color: $text-muted;
        text-style: italic;
    }
    """

    def __init__(self, series_id: str, current_session_id: str):
        super().__init__()
        self.series_id = series_id
        self.current_session_id = current_session_id
        self.sessions = []
        self.selected_index = 0

    def compose(self) -> ComposeResult:
        """Create the session list UI"""
        with Container(id="session-dialog"):
            yield Static("📚 Sessions - Press Enter to switch, Ctrl+F to fork", classes="session-header")
            yield VerticalScroll(id="session-list")
            yield Static("Press Escape to close", classes="session-meta")

    def on_mount(self) -> None:
        """Load and display sessions"""
        self.sessions = storage.list_sessions(self.series_id)

        # Find current session index
        for i, session in enumerate(self.sessions):
            if session["session_id"] == self.current_session_id:
                self.selected_index = i
                break

        self.refresh_list()

    def refresh_list(self):
        """Refresh the session list display"""
        container = self.query_one("#session-list", VerticalScroll)
        container.remove_children()

        for i, session in enumerate(self.sessions):
            is_current = session["session_id"] == self.current_session_id
            is_selected = i == self.selected_index

            # Build session info
            title = session.get("title", "Untitled")
            created = session.get("created_at", "Unknown")
            session_id = session["session_id"][:8]  # Short ID

            if is_current:
                marker = "→ "
                style = "session-item-active"
            else:
                marker = "  "
                style = "session-item"

            # Format display
            text = Text()
            text.append(f"{marker}{i+1}. ", style="bold")
            text.append(f"{title}\n", style="bold cyan" if is_selected else "")
            text.append(f"   ID: {session_id} | Created: {created}", style="dim")

            item = Static(text, classes=style)
            container.mount(item)

    def action_select_session(self) -> None:
        """Switch to selected session"""
        if 0 <= self.selected_index < len(self.sessions):
            selected = self.sessions[self.selected_index]
            self.dismiss({"action": "switch", "session_id": selected["session_id"]})

    def action_fork_session(self) -> None:
        """Fork the current session"""
        self.dismiss({"action": "fork"})

    def action_dismiss(self) -> None:
        """Close the modal"""
        self.dismiss(None)

    def on_key(self, event) -> None:
        """Handle arrow key navigation"""
        if event.key == "up":
            self.selected_index = max(0, self.selected_index - 1)
            self.refresh_list()
        elif event.key == "down":
            self.selected_index = min(len(self.sessions) - 1, self.selected_index + 1)
            self.refresh_list()


class PrometheusApp(App):
    """Main TUI application for Prometheus"""

    CSS = """
    Screen {
        background: $surface;
    }

    #header-container {
        dock: top;
        height: 4;
        background: $primary;
        padding: 0 2;
    }

    #title {
        content-align: center middle;
        text-style: bold;
    }

    #session-title {
        content-align: center middle;
        text-style: italic;
        color: $text-muted;
    }

    #messages-container {
        height: 1fr;
        overflow-y: scroll;
        background: $surface;
        padding: 1 2;
    }

    MessageWidget {
        margin: 1 0;
        padding: 1;
        background: $panel;
        border: solid $primary-lighten-1;
    }

    MessageWidget.user {
        background: $primary-darken-2;
        border: solid $accent;
    }

    MessageWidget.assistant.working {
        border: thick $warning;
    }

    #input-container {
        dock: bottom;
        height: auto;
        background: $panel;
        padding: 1 2;
    }

    #input-field {
        width: 1fr;
    }

    #input-field:disabled {
        opacity: 0.6;
    }

    #send-button {
        width: auto;
        margin-left: 1;
    }

    #status-indicator {
        width: auto;
        margin-left: 1;
        color: $text-muted;
    }

    #status-indicator.working {
        color: $warning;
        text-style: bold;
    }

    #status-indicator.ready {
        color: $success;
    }

    .status {
        color: $text-muted;
        text-style: italic;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit", show=True),
        Binding("ctrl+n", "new_chat", "New Chat", show=True),
        Binding("ctrl+s", "show_sessions", "Sessions", show=True),
        Binding("ctrl+t", "toggle_todo", "Toggle Todo", show=False),
        Binding("escape", "interrupt_stream", "Interrupt", show=False),
    ]

    is_streaming = reactive(False)
    current_series_id: str = None
    current_session_id: str = None
    current_session_title: str = reactive("New Session")
    current_client = None  # Track the SDK client for interruption
    loading_task = None  # Background task for loading animation

    def compose(self) -> ComposeResult:
        """Compose the UI layout"""
        yield Header(show_clock=True)

        with Container(id="header-container"):
            yield Static("📚 OpenEDU Agent - Educational Knowledge Curator", id="title")
            yield Static("", id="session-title")

        # Add TodoBar at the top
        yield TodoBar(id="todo-bar")

        yield MessagesContainer(id="messages-container")

        with Horizontal(id="input-container"):
            yield Input(
                placeholder="Ask anything...",
                id="input-field",
            )
            yield Static("●  Ready", id="status-indicator", classes="ready")
            yield Button("Send", id="send-button", variant="primary")

        yield Footer()

    async def on_mount(self) -> None:
        """Initialize the application"""
        # Load or create default series/session
        await self.load_or_create_session()

        # Focus the input field
        self.query_one("#input-field", Input).focus()

    async def load_or_create_session(self):
        """Load the most recent session or create a new one"""
        # Create or get default series
        try:
            series_info = storage.get_series("default")
            self.current_series_id = "default"
        except FileNotFoundError:
            series_info = storage.create_series("default", "Default series for TUI")
            self.current_series_id = series_info["series_id"]

        # Try to get existing sessions
        sessions = storage.list_sessions(self.current_series_id)

        if sessions:
            # Resume most recent session (sessions are sorted by created_at descending)
            latest_session = sessions[0]
            self.current_session_id = latest_session["session_id"]
            self.current_session_title = latest_session.get("title", "Untitled")

            # Load messages
            messages_container = self.query_one("#messages-container", MessagesContainer)
            messages = storage.get_messages(self.current_series_id, self.current_session_id)

            if messages:
                for msg in messages:
                    messages_container.add_message(msg["role"], msg["content"])
            else:
                messages_container.add_message(
                    "system",
                    f"📂 Resumed session: {self.current_session_title}"
                )

            # Load todos
            todos = storage.load_todos(self.current_series_id, self.current_session_id)
            todo_bar = self.query_one("#todo-bar", TodoBar)
            todo_bar.update_todos(todos)
        else:
            # No existing sessions, create new one
            await self.create_new_session()

        # Update title display
        self.update_session_title()

    async def create_new_session(self):
        """Create a new chat session"""
        # Close existing client if any
        await close_session_client(self)

        # Create or get default series
        try:
            series_info = storage.get_series("default")
            self.current_series_id = "default"
        except FileNotFoundError:
            series_info = storage.create_series("default", "Default series for TUI")
            self.current_series_id = series_info["series_id"]

        # Create a new session
        session_info = storage.create_session(
            self.current_series_id,
            f"Session {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        self.current_session_id = session_info["session_id"]
        self.current_session_title = session_info["title"]

        messages_container = self.query_one("#messages-container", MessagesContainer)
        messages_container.remove_children()
        messages_container.add_message(
            "system",
            f"New session created: {session_info['title']}"
        )

        # Clear TodoBar for new session
        todo_bar = self.query_one("#todo-bar", TodoBar)
        todo_bar.update_todos([])

        # Update title display
        self.update_session_title()

    async def animate_loading(self, messages_container):
        """Animate the loading indicator with cycling dots"""
        dots = ["", ".", "..", "..."]
        idx = 0
        try:
            while True:
                messages_container.update_last_message(f"_Thinking{dots[idx]}_")
                idx = (idx + 1) % len(dots)
                await asyncio.sleep(0.5)
        except asyncio.CancelledError:
            pass

    async def action_new_chat(self) -> None:
        """Create a new chat session"""
        await self.create_new_session()

    async def action_toggle_todo(self) -> None:
        """Toggle the todo bar expansion"""
        todo_bar = self.query_one("#todo-bar", TodoBar)
        todo_bar.toggle_expanded()

    def action_show_sessions(self) -> None:
        """Show session list modal"""
        if not self.is_streaming:
            self.run_worker(self._show_sessions_worker())

    async def _show_sessions_worker(self) -> None:
        """Worker for showing session modal"""
        result = await self.push_screen_wait(
            SessionListScreen(self.current_series_id, self.current_session_id)
        )
        if result:
            if result["action"] == "switch":
                await self.switch_to_session(result["session_id"])
            elif result["action"] == "fork":
                await self.fork_current_session()

    async def switch_to_session(self, session_id: str) -> None:
        """Switch to a different session"""
        if session_id == self.current_session_id:
            return

        # Close current client
        await close_session_client(self)

        # Load the new session
        self.current_session_id = session_id
        session_info = [s for s in storage.list_sessions(self.current_series_id) if s["session_id"] == session_id][0]
        self.current_session_title = session_info.get("title", "Untitled")

        # Clear and reload messages
        messages_container = self.query_one("#messages-container", MessagesContainer)
        messages_container.remove_children()

        # Load session history
        messages = storage.get_messages(self.current_series_id, session_id)
        for msg in messages:
            messages_container.add_message(msg["role"], msg["content"])

        # Load todos
        todos = storage.load_todos(self.current_series_id, session_id)
        todo_bar = self.query_one("#todo-bar", TodoBar)
        todo_bar.update_todos(todos)

        # Update title display
        self.update_session_title()

        messages_container.add_message(
            "system",
            f"📂 Switched to session: {self.current_session_title}"
        )

    async def fork_current_session(self) -> None:
        """Fork the current session into a new one"""
        # Create new session
        new_session = storage.create_session(
            self.current_series_id,
            f"{self.current_session_title} (Fork) {datetime.now().strftime('%H:%M')}"
        )

        # Copy all messages from current session
        messages = storage.get_messages(self.current_series_id, self.current_session_id)
        for msg in messages:
            storage.append_message(self.current_series_id, new_session["session_id"], msg["role"], msg["content"])

        # Copy todos
        todos = storage.load_todos(self.current_series_id, self.current_session_id)
        storage.save_todos(self.current_series_id, new_session["session_id"], todos)

        # Copy SDK session ID to enable forking
        sdk_session_id = storage.load_sdk_session_id(self.current_series_id, self.current_session_id)
        if sdk_session_id:
            storage.save_sdk_session_id(self.current_series_id, new_session["session_id"], sdk_session_id)

        # Switch to the forked session
        await self.switch_to_session(new_session["session_id"])

        messages_container = self.query_one("#messages-container", MessagesContainer)
        messages_container.add_message(
            "system",
            "🍴 Session forked! You can now explore different approaches from this point."
        )

    def update_session_title(self) -> None:
        """Update the session title display"""
        session_title_widget = self.query_one("#session-title", Static)
        session_title_widget.update(f"[dim]Session: {self.current_session_title}[/dim]")

    def watch_current_session_title(self, new_title: str) -> None:
        """Watch for changes to session title and update display"""
        self.update_session_title()

    async def action_interrupt_stream(self) -> None:
        """Interrupt the current stream using the official SDK method"""
        if self.is_streaming and self.current_client:
            try:
                # Use the official SDK interrupt method
                await self.current_client.interrupt()

                # Cancel the loading animation
                if self.loading_task:
                    self.loading_task.cancel()
                    self.loading_task = None

                # Update the existing assistant message to show interruption
                messages_container = self.query_one("#messages-container", MessagesContainer)
                if messages_container.children:
                    last_msg = messages_container.children[-1]
                    if isinstance(last_msg, MessageWidget) and last_msg.role == "assistant":
                        last_msg.content_text += "\n\n⏸️ Stream interrupted. Session state is preserved. Continue when ready."
                        last_msg.update()

                # Stop the streaming state but keep client for resume
                self.is_streaming = False
                self.set_status_ready()

            except Exception as e:
                # Fallback if interrupt fails - update existing message instead
                messages_container = self.query_one("#messages-container", MessagesContainer)
                if messages_container.children:
                    last_msg = messages_container.children[-1]
                    if isinstance(last_msg, MessageWidget) and last_msg.role == "assistant":
                        last_msg.content_text += f"\n\n⚠️ Interrupt failed: {str(e)}. Session state preserved."
                        last_msg.update()
                else:
                    # Fallback to adding system message if no assistant message exists
                    messages_container.add_message(
                        "system",
                        f"⚠️ Interrupt failed: {str(e)}. Session state preserved."
                    )

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press"""
        if event.button.id == "send-button":
            await self.send_message()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission (Enter key)"""
        if event.input.id == "input-field":
            await self.send_message()

    async def send_message(self) -> None:
        """Send the user's message and kick off streaming in background"""
        if self.is_streaming:
            return

        input_field = self.query_one("#input-field", Input)
        message = input_field.value.strip()

        if not message:
            return

        input_field.value = ""
        input_field.disabled = True
        messages_container = self.query_one("#messages-container", MessagesContainer)
        messages_container.add_message("user", message)

        todo_bar = self.query_one("#todo-bar", TodoBar)
        existing_todos = storage.load_todos(self.current_series_id, self.current_session_id)
        todo_bar.update_todos(existing_todos)

        messages_container.add_message("assistant", "_Thinking_")

        # Update status to working AFTER creating assistant message
        self.set_status_working()

        self.loading_task = asyncio.create_task(self.animate_loading(messages_container))

        # Launch streaming so UI stays responsive
        self.is_streaming = True
        asyncio.create_task(self._stream_response(message, messages_container, todo_bar))

    def set_status_working(self):
        """Update UI to show agent is working"""
        status = self.query_one("#status-indicator", Static)
        status.update("●  Working...")
        status.set_class(False, "ready")
        status.set_class(True, "working")

        # Apply working style to last assistant message
        messages_container = self.query_one("#messages-container", MessagesContainer)
        if messages_container.children:
            last_msg = messages_container.children[-1]
            if isinstance(last_msg, MessageWidget) and last_msg.role == "assistant":
                last_msg.add_class("working")

    def set_status_ready(self):
        """Update UI to show agent is ready"""
        status = self.query_one("#status-indicator", Static)
        status.update("●  Ready")
        status.set_class(True, "ready")
        status.set_class(False, "working")

        # Remove working style from all assistant messages
        messages_container = self.query_one("#messages-container", MessagesContainer)
        for widget in messages_container.query(MessageWidget):
            if widget.role == "assistant":
                widget.remove_class("working")

        input_field = self.query_one("#input-field", Input)
        input_field.disabled = False

    async def _stream_response(self, message: str, messages_container: MessagesContainer, todo_bar: TodoBar):
        accumulated_text = ""
        active_tools: Dict[str, MessageWidget] = {}
        first_content = True

        try:
            async for event in agent_event_stream_with_client(
                self, series_id=self.current_series_id, session_id=self.current_session_id, user_message=message
            ):
                if event["type"] == "delta":
                    if first_content:
                        if self.loading_task:
                            self.loading_task.cancel()
                            self.loading_task = None
                        accumulated_text = ""
                        first_content = False
                    accumulated_text += event.get("text", "")
                    messages_container.update_last_message(accumulated_text)

                elif event["type"] == "tool_start":
                    if first_content:
                        if self.loading_task:
                            self.loading_task.cancel()
                            self.loading_task = None
                        accumulated_text = ""
                        first_content = False
                    tool_name = event.get("name", "unknown")
                    tool_use_id = event.get("tool_use_id", "")
                    tool_input = event.get("input", {})
                    summary = summarize_tool_input(tool_name, tool_input)
                    widget = messages_container.add_message(
                        "tool",
                        summary,
                        meta={"tool_name": tool_name.replace("mcp__", "").replace("__", ":"), "status": "RUNNING"},
                    )
                    active_tools[tool_use_id] = widget

                elif event["type"] == "tool_result":
                    tool_use_id = event.get("tool_use_id", "")
                    widget = active_tools.get(tool_use_id)
                    is_error = event.get("is_error", False)
                    summary = summarize_tool_output(event.get("name"), event.get("output"), is_error)
                    if widget:
                        widget.meta["status"] = "FAILED" if is_error else "DONE"
                        widget.content_text = summary
                        widget.refresh(layout=True)
                        active_tools.pop(tool_use_id, None)

                elif event["type"] == "todos":
                    todos = event.get("todos", [])
                    # Only update the TodoBar, don't show in message text
                    todo_bar.update_todos(todos)

                elif event["type"] == "error":
                    accumulated_text += f"\n\n**Error:** {event.get('error', 'Unknown error')}"
                    messages_container.update_last_message(accumulated_text)

        except Exception as e:
            messages_container.update_last_message(f"Error: {str(e)}")
        finally:
            if self.loading_task:
                self.loading_task.cancel()
                self.loading_task = None
            self.is_streaming = False
            # Reset status to ready
            self.set_status_ready()


async def agent_event_stream_with_client(tui_app, series_id: str, session_id: str, user_message: str):
    """Modified version that keeps client alive for interruption and multi-round conversations"""
    from openedu_agent.agent import _build_options
    from claude_agent_sdk import ClaudeSDKClient
    from claude_agent_sdk.types import (
        AssistantMessage,
        TextBlock,
        ToolUseBlock,
        ToolResultBlock,
        SystemMessage,
    )
    from openedu_agent import storage

    # Check if we already have a client for this session
    if not hasattr(tui_app, '_session_client') or tui_app._session_client is None:
        options = _build_options(series_id)

        # Create new client for this session
        client = ClaudeSDKClient(options=options)
        await client.connect()

        # Store client for reuse
        tui_app._session_client = client
        tui_app.current_client = client

        # Load SDK session ID if it exists and resume
        sdk_session_id = storage.load_sdk_session_id(series_id, session_id)
        if sdk_session_id:
            await client.resume(sdk_session_id)
    else:
        # Reuse existing client
        client = tui_app.current_client

    assistant_messages: List[str] = []
    current_assistant_text = []
    todos: List[dict] = storage.load_todos(series_id, session_id)
    last_was_tool = False

    # Persist the incoming user message before streaming begins
    storage.append_message(series_id, session_id, "user", user_message)

    try:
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
                    storage.append_message(series_id, session_id, "assistant", "".join(current_assistant_text))
                    current_assistant_text = []
                    last_was_tool = False

                # Process each block
                for block in blocks:
                    if isinstance(block, TextBlock):
                        text = block.text
                        current_assistant_text.append(text)
                        yield {"type": "delta", "text": text}

                    elif isinstance(block, ToolUseBlock):
                        # Special handling for TodoWrite
                        if block.name == "TodoWrite" and isinstance(block.input, dict):
                            new_todos = block.input.get("todos", [])
                            if new_todos:
                                todos = new_todos
                                storage.save_todos(series_id, session_id, todos)
                                yield {"type": "todos", "todos": todos}
                        else:
                            # Convert tool use to our event format
                            yield {
                                "type": "tool_start",
                                "name": block.name,
                                "tool_use_id": block.id,
                                "input": block.input,
                            }
                        last_was_tool = True

                    elif isinstance(block, ToolResultBlock):
                        # Yield tool result events so markers can be replaced
                        yield {
                            "type": "tool_result",
                            "tool_use_id": block.tool_use_id,
                            "output": block.content,
                            "is_error": block.is_error,
                        }

                # Save assistant message if it ends here
                if not has_tool and current_assistant_text:
                    storage.append_message(series_id, session_id, "assistant", "".join(current_assistant_text))
                    current_assistant_text = []

            elif isinstance(message, AssistantMessage):
                # Handle direct assistant messages (fallback)
                for block in message.content:
                    if isinstance(block, TextBlock):
                        current_assistant_text.append(block.text)
                        yield {"type": "delta", "text": block.text}

            # Check for completion
            if hasattr(message, 'stop_reason') and message.stop_reason:
                # Save any remaining assistant text
                if current_assistant_text:
                    storage.append_message(series_id, session_id, "assistant", "".join(current_assistant_text))
                    current_assistant_text = []

                # Save final todos
                storage.save_todos(series_id, session_id, todos)
                yield {"type": "completed", "stop_reason": message.stop_reason}
                break

    except Exception as e:
        yield {"type": "error", "error": str(e)}

    finally:
        # Don't close the client - keep it alive for multi-round conversations
        pass


async def close_session_client(tui_app):
    """Close the session client when switching sessions"""
    if hasattr(tui_app, '_session_client') and tui_app._session_client:
        # Close the client connection
        try:
            await tui_app._session_client.close()
        except:
            pass  # Ignore errors during cleanup

        tui_app._session_client = None
        tui_app.current_client = None


def main():
    """Run the Prometheus TUI"""
    app = PrometheusApp()
    app.run()


if __name__ == "__main__":
    main()
