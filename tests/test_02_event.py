from PyQt5.QtWidgets import QMessageBox, QPushButton

from input_tab import InputTab


def test_calculate_button_warns_when_liabilities_are_zero(qapp, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))
    tab = InputTab()
    button = next(
        button for button in tab.findChildren(QPushButton)
        if button.text() == "Абсолютная ликвидность"
    )

    button.click()

    assert len(warnings) == 1
    assert warnings[0][1] == "Проверьте исходные данные"
    assert "должны быть больше нуля" in warnings[0][2]
    assert tab.result_fields["absolute_ratio"].text() == ""
