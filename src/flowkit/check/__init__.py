"""check(): the mistakes Power Automate would only report when the flow is saved or run."""

from .checker import FlowCheckError, check

__all__ = [
    "FlowCheckError",
    "check",
]
