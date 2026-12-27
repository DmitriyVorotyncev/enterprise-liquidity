from decimal import Decimal

from input_tab import norm_status


def test_lower_bound_is_within_norm():
    assert norm_status(Decimal("0.2"), "0.2", "0.5") == "в пределах нормы"
