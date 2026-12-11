"""Central configuration. The only place a model id may be written down."""

from typing import Literal

from pydantic import BaseModel, Field

Effort = Literal["low", "medium", "high", "xhigh", "max"]

DEFAULT_MODEL = "claude-opus-5-5"

# Server-side refusal fallback: if a safety classifier declines a request, the API re-runs it
# on the model Anthropic recommends for that refusal category, inside the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AgentSettings(BaseModel):
    """Per-agent model settings, so each agent can be tuned for cost vs quality."""

    model: str = DEFAULT_MODEL
    max_tokens: int = Field(default=16_000, gt=0)
    # Claude Opus 5.5 defaults to "medium"; we set it explicitly so runs are reproducible.
    effort: Effort = "medium"


# The only directory agents may write to.
TARGET_DIR = "target"
