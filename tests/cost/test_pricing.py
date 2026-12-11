import pytest

from factory.config import DEFAULT_MODEL
from factory.cost.pricing import UnknownModelPriceError, price_for


def test_default_model_has_a_price() -> None:
    assert price_for(DEFAULT_MODEL).input > 0


def test_unknown_model_fails_loudly() -> None:
    with pytest.raises(UnknownModelPriceError, match="pricing.py"):
        price_for("claude-imaginary-9")
