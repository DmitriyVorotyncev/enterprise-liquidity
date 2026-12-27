import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication

from input_tab import InputTab


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def amounts():
    return {
        "current_assets": 1600,
        "cash": 160,
        "short_term_investments": 80,
        "other_current_assets": 400,
        "short_term_liabilities": 1000,
        "deferred_income": 100,
        "provisions": 100,
    }


@pytest.fixture
def filled_tab(qapp, amounts):
    tab = InputTab()
    for field, value in amounts.items():
        tab.amount_fields[field].setValue(value)
    yield tab
    tab.close()
