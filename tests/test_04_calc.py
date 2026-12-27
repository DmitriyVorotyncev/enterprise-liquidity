def test_absolute_liquidity_is_calculated_and_displayed(filled_tab):
    # (160 + 80) / (1000 - 100 - 100) = 0,3
    filled_tab.calculate("absolute_ratio")

    assert filled_tab.result_fields["absolute_ratio"].text() == (
        "0,3000 — в пределах нормы"
    )
