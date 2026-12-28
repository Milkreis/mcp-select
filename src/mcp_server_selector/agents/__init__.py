"""Agent adapters — each agent (Claude, Codex, ...) has its own MCP config layout."""

from .base import AgentAdapter, AgentInfo
from .claude import ClaudeAdapter
from .codex import CodexAdapter
from .detect import detect_all, pick_active
from .gemini import GeminiAdapter
from .goose import GooseAdapter

__all__ = [
    "AgentInfo",
    "AgentAdapter",
    "ClaudeAdapter",
    "CodexAdapter",
    "GooseAdapter",
    "GeminiAdapter",
    "detect_all",
    "pick_active",
]
