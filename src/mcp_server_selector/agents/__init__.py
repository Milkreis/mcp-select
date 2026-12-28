"""Agent adapters — each agent (Claude, Codex, ...) has its own MCP config layout."""

from .base import AgentInfo, AgentAdapter
from .claude import ClaudeAdapter
from .codex import CodexAdapter
from .goose import GooseAdapter
from .gemini import GeminiAdapter
from .detect import detect_all, pick_active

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
