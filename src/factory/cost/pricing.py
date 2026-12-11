"""Per-model token prices in US dollars per million tokens.

Source: https://platform.claude.com/docs/en/about-claude/pricing (checked 2026-12-11).
Update this table, and its date, when prices change.
"""

from pydantic import BaseModel, Field

PRICES_AS_OF = "2026-12-11"


class ModelPrice(BaseModel):
    """Dollar price per million tokens for one model."""

    input: float = Field(ge=0)
    output: float = Field(ge=0)
    cache_read: float = Field(ge=0)
    cache_write: float = Field(ge=0)  # 5-minute cache writes cost 1.25x input


PRICES: dict[str, ModelPrice] = {
    "claude-opus-5-5": ModelPrice(input=4.00, output=20.00, cache_read=0.20, cache_write=5.00),
    "claude-opus-5": ModelPrice(input=5.00, output=25.00, cache_read=0.50, cache_write=6.25),
    "claude-opus-4-8": ModelPrice(input=5.00, output=25.00, cache_read=0.50, cache_write=6.25),
    "claude-sonnet-5-5": ModelPrice(input=2.00, output=10.00, cache_read=0.10, cache_write=2.50),
}


class UnknownModelPriceError(KeyError):
    """Raised when a model has no entry in the price table."""


def price_for(model: str) -> ModelPrice:
    """Return the price row for `model`, failing loudly rather than reporting $0."""
    try:
        return PRICES[model]
    except KeyError:
        raise UnknownModelPriceError(
            f"No price for model {model!r}. Add it to factory/cost/pricing.py."
        ) from None
