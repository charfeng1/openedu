from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .config import DATA_DIR


def _series_dir(series_id: str) -> Path:
    return DATA_DIR / series_id


def _series_meta_path(series_id: str) -> Path:
    return _series_dir(series_id) / "series.json"


def _sessions_dir(series_id: str) -> Path:
    return _series_dir(series_id) / "sessions"


def _session_dir(series_id: str, session_id: str) -> Path:
    return _sessions_dir(series_id) / session_id


def _session_meta_path(series_id: str, session_id: str) -> Path:
    return _session_dir(series_id, session_id) / "session.json"


def _sdk_session_path(series_id: str, session_id: str) -> Path:
    return _session_dir(series_id, session_id) / "sdk_session.txt"


def _conversation_path(series_id: str, session_id: str) -> Path:
    return _session_dir(series_id, session_id) / "conversation.json"


def _todos_path(series_id: str, session_id: str) -> Path:
    return _session_dir(series_id, session_id) / "todos.json"


def _workspace_dir(series_id: str) -> Path:
    return _series_dir(series_id) / "workspace"


def _draft_artifacts_path(series_id: str, session_id: str) -> Path:
    return _session_dir(series_id, session_id) / "draft_artifacts.json"


def _published_artifacts_path(series_id: str, session_id: str) -> Path:
    return _session_dir(series_id, session_id) / "published_artifacts.json"


def _search_results_dir(series_id: str) -> Path:
    return _series_dir(series_id) / "workspace" / "search_results"


def list_series() -> List[Dict[str, Any]]:
    results = []
    for path in DATA_DIR.glob("*/series.json"):
        results.append(json.loads(path.read_text()))
    return results


def create_series(name: str, description: str | None = None) -> Dict[str, Any]:
    series_id = uuid.uuid4().hex
    series_path = _series_dir(series_id)
    series_path.mkdir(parents=True, exist_ok=True)
    (_sessions_dir(series_id)).mkdir(parents=True, exist_ok=True)
    _workspace_dir(series_id).mkdir(parents=True, exist_ok=True)

    meta = {
        "series_id": series_id,
        "name": name,
        "description": description or "",
        "created_at": datetime.utcnow().isoformat() + "Z",
    }
    _series_meta_path(series_id).write_text(json.dumps(meta, indent=2))
    return meta


def get_series(series_id: str) -> Dict[str, Any]:
    path = _series_meta_path(series_id)
    if not path.exists():
        raise FileNotFoundError(f"Series {series_id} not found")
    return json.loads(path.read_text())


def create_session(series_id: str, title: str | None = None) -> Dict[str, Any]:
    series_dir = _series_dir(series_id)
    if not series_dir.exists():
        raise FileNotFoundError(f"Series {series_id} not found")

    session_id = uuid.uuid4().hex
    session_path = _session_dir(series_id, session_id)
    session_path.mkdir(parents=True, exist_ok=True)
    (_sessions_dir(series_id)).mkdir(parents=True, exist_ok=True)

    meta = {
        "session_id": session_id,
        "series_id": series_id,
        "title": title or f"Session {session_id[:6]}",
        "created_at": datetime.utcnow().isoformat() + "Z",
    }
    _session_meta_path(series_id, session_id).write_text(json.dumps(meta, indent=2))
    _conversation_path(series_id, session_id).write_text(json.dumps([], indent=2))
    _todos_path(series_id, session_id).write_text(json.dumps([], indent=2))
    _draft_artifacts_path(series_id, session_id).write_text(json.dumps({}, indent=2))
    _published_artifacts_path(series_id, session_id).write_text(json.dumps({}, indent=2))
    return meta


def list_sessions(series_id: str) -> List[Dict[str, Any]]:
    results = []
    sessions_dir = _sessions_dir(series_id)
    if not sessions_dir.exists():
        return results
    for path in sessions_dir.glob("*/session.json"):
        results.append(json.loads(path.read_text()))
    return results


def _load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text())


def append_message(series_id: str, session_id: str, role: str, content: str) -> None:
    path = _conversation_path(series_id, session_id)
    messages = _load_json(path, [])
    messages.append(
        {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
    )
    path.write_text(json.dumps(messages, indent=2))


def load_messages(series_id: str, session_id: str) -> List[Dict[str, Any]]:
    return _load_json(_conversation_path(series_id, session_id), [])


def save_todos(series_id: str, session_id: str, todos: List[Dict[str, Any]]) -> None:
    _todos_path(series_id, session_id).write_text(json.dumps(todos, indent=2))


def load_todos(series_id: str, session_id: str) -> List[Dict[str, Any]]:
    return _load_json(_todos_path(series_id, session_id), [])


def series_workspace(series_id: str) -> Path:
    path = _workspace_dir(series_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_draft_artifacts(series_id: str, session_id: str) -> Dict[str, Any]:
    return _load_json(_draft_artifacts_path(series_id, session_id), {})


def save_draft_artifacts(series_id: str, session_id: str, artifacts: Dict[str, Any]) -> None:
    _draft_artifacts_path(series_id, session_id).write_text(json.dumps(artifacts, indent=2))


def load_published_artifacts(series_id: str, session_id: str) -> Dict[str, Any]:
    return _load_json(_published_artifacts_path(series_id, session_id), {})


def publish_artifacts(series_id: str, session_id: str) -> Dict[str, Any]:
    draft = load_draft_artifacts(series_id, session_id)
    _published_artifacts_path(series_id, session_id).write_text(json.dumps(draft, indent=2))
    return draft


def save_sdk_session_id(series_id: str, session_id: str, sdk_session_id: str) -> None:
    """Save the SDK session ID for resuming conversations"""
    _sdk_session_path(series_id, session_id).write_text(sdk_session_id)


def load_sdk_session_id(series_id: str, session_id: str) -> str | None:
    """Load the SDK session ID if it exists"""
    path = _sdk_session_path(series_id, session_id)
    if not path.exists():
        return None
    return path.read_text().strip()


def list_search_results(series_id: str) -> List[Dict[str, Any]]:
    directory = _search_results_dir(series_id)
    if not directory.exists():
        return []
    results = []
    for path in directory.glob("*.json"):
        stat = path.stat()
        results.append(
            {
                "filename": path.name,
                "modified_at": stat.st_mtime,
                "size": stat.st_size,
            }
        )
    results.sort(key=lambda item: item["modified_at"], reverse=True)
    return results


def read_search_result(series_id: str, filename: str) -> Dict[str, Any]:
    directory = _search_results_dir(series_id)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    target = target.resolve()
    if not str(target).startswith(str(directory.resolve())):
        raise FileNotFoundError("Invalid filename")
    if not target.exists():
        raise FileNotFoundError(f"Search result {filename} not found")
    return json.loads(target.read_text())


def import_latest_search_result(series_id: str, session_id: str) -> Dict[str, Any]:
    results = list_search_results(series_id)
    if not results:
        raise FileNotFoundError("No search results found")
    latest = results[0]
    content = read_search_result(series_id, latest["filename"])
    save_draft_artifacts(series_id, session_id, content)
    return {"filename": latest["filename"], "artifacts": content}
