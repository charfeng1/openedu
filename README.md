# OpenEDU - Educational Knowledge Curator

A terminal-based AI assistant for discovering and organizing educational content.

## Quick Start

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Set up environment variables:**
   Create a `.env` file with:
   ```
   ANTHROPIC_API_KEY=your_key_here
   FIRECRAWL_API_KEY=your_key_here
   CONTEXT7_API_KEY=your_key_here
   ```

3. **Run the TUI:**
   ```bash
   uv run prometheus-tui
   ```

## Features

- 🎯 Interactive TUI with session management
- 📚 Research educational content
- 🗂️ Organize into curricula
- 🌐 Generate learning websites
- ✅ Todo tracking with progress visualization
- 💾 Persistent sessions across restarts

## Keyboard Shortcuts

- **Ctrl+N**: New session
- **Ctrl+S**: Session list (switch/fork)
- **Ctrl+T**: Toggle todo list
- **Ctrl+C**: Quit
- **Escape**: Interrupt current operation

## Directory Structure

```
prometheus/           # Core application logic
skills/              # Educational skills (research, organize, generate)
data/                # Persistent storage (sessions, todos, workspace)
tui.py              # Terminal UI
cli.py              # Command-line interface
```

## Data Storage

All data is stored in `./data/series/default/`:
- Session history
- Todo lists
- Generated curricula
- Workspace files

Sessions persist across TUI restarts.
