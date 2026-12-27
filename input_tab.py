from decimal import Decimal

from PyQt5.QtCore import QDate, QLocale, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QColorDialog, QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from database import DEFAULT_COLOR, ENTERPRISES, save_record


AMOUNTS = (
    ("current_assets", "Оборотные активы"),
    ("cash", "Денежные средства"),
    ("short_term_investments", "Краткосрочные финансовые вложения"),
    ("other_current_assets", "Прочие оборотные активы"),
    ("short_term_liabilities", "Краткосрочные обязательства"),
    ("deferred_income", "Доходы будущих периодов"),
    ("provisions", "Оценочные обязательства"),
)

RATIOS = (
    ("absolute_ratio", "Абсолютная ликвидность", "0.2", "0.5"),
    ("quick_ratio", "Промежуточная ликвидность", "0.7", "1.0"),
    ("current_ratio", "Текущая ликвидность", "1.5", "2.5"),
)


def calculate_ratios(amounts):
    liabilities = (
        amounts["short_term_liabilities"] - amounts["deferred_income"]
        - amounts["provisions"]
    )
    if liabilities <= 0:
        raise ValueError(
            "Краткосрочные обязательства за вычетом доходов будущих периодов "
            "и оценочных обязательств должны быть больше нуля."
        )
    liquid_assets = amounts["cash"] + amounts["short_term_investments"]
    return {
        "absolute_ratio": liquid_assets / liabilities,
        "quick_ratio": (liquid_assets + amounts["other_current_assets"]) / liabilities,
        "current_ratio": amounts["current_assets"] / liabilities,
    }


def norm_status(value, lower, upper):
    if value < Decimal(lower):
        return "ниже нормы"
    if value > Decimal(upper):
        return "выше нормы"
    return "в пределах нормы"


class InputTab(QWidget):
    record_saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.amount_fields = {}
        self.result_fields = {}
        self.chart_color = DEFAULT_COLOR

        layout = QVBoxLayout(self)
        source_box = QGroupBox("Исходные данные")
        form = QFormLayout(source_box)
        layout.addWidget(source_box)

        self.enterprise = QComboBox()
        self.enterprise.addItems(ENTERPRISES)
        form.addRow("Предприятие", self.enterprise)

        self.year = QSpinBox()
        self.year.setRange(1900, 9999)
        self.year.setValue(QDate.currentDate().year())
        form.addRow("Год", self.year)

        self.locale_ru = QLocale(QLocale.Russian, QLocale.Russia)
        for key, label in AMOUNTS:
            field = QDoubleSpinBox()
            field.setLocale(self.locale_ru)
            field.setRange(0, 999_999_999_999.99)
            field.setDecimals(2)
            field.setGroupSeparatorShown(True)
            field.valueChanged.connect(self.clear_results)
            self.amount_fields[key] = field
            form.addRow(f"{label}, руб.", field)

        results_box = QGroupBox("Расчёт коэффициентов")
        results_form = QFormLayout(results_box)
        layout.addWidget(results_box)
        for key, label, lower, upper in RATIOS:
            button = QPushButton(label)
            result = QLineEdit()
            result.setReadOnly(True)
            result.setPlaceholderText(f"Норма {lower}–{upper}".replace(".", ","))
            button.clicked.connect(lambda checked=False, name=key: self.calculate(name))
            self.result_fields[key] = result
            results_form.addRow(button, result)

        self.conclusion = QLabel()
        self.conclusion.setWordWrap(True)
        results_form.addRow(self.conclusion)

        actions = QHBoxLayout()
        self.color_button = QPushButton("Цвет графика…")
        self.color_button.clicked.connect(self.choose_color)
        self.update_color_button()
        actions.addWidget(self.color_button)
        actions.addStretch()

        save_button = QPushButton("Сохранить в БД")
        save_button.clicked.connect(self.save)
        actions.addWidget(save_button)
        layout.addLayout(actions)

        self.status = QLabel()
        layout.addWidget(self.status)
        layout.addStretch()

        self.year.valueChanged.connect(self.clear_status)
        self.enterprise.currentIndexChanged.connect(self.clear_status)

    def clear_status(self):
        self.status.clear()

    def clear_results(self):
        for result in self.result_fields.values():
            result.clear()
        self.conclusion.clear()
        self.clear_status()

    def read_amounts(self):
        return {
            key: Decimal(str(field.value()))
            for key, field in self.amount_fields.items()
        }

    def show_results(self, ratios, selected=None):
        for key, label, lower, upper in RATIOS:
            if selected is None or selected == key:
                value = ratios[key]
                status = norm_status(value, lower, upper)
                number = f"{value:.4f}".replace(".", ",")
                self.result_fields[key].setText(f"{number} — {status}")

        if all(field.text() for field in self.result_fields.values()):
            below_minimum = any(
                ratios[key] < Decimal(lower) for key, _, lower, _ in RATIOS
            )
            if below_minimum:
                conclusion = "Есть риск затруднений с краткосрочными платежами."
            else:
                conclusion = "Все коэффициенты достигают нижних границ нормативов."
            self.conclusion.setText(conclusion)

    def calculate(self, key):
        try:
            ratios = calculate_ratios(self.read_amounts())
        except ValueError as error:
            QMessageBox.warning(self, "Проверьте исходные данные", str(error))
            return
        self.show_results(ratios, key)

    def choose_color(self):
        color = QColorDialog.getColor(
            QColor(self.chart_color), self, "Выбор цвета столбцов"
        )
        if color.isValid():
            self.chart_color = color.name()
            self.update_color_button()
            self.clear_status()

    def update_color_button(self):
        swatch = QPixmap(16, 16)
        swatch.fill(QColor(self.chart_color))
        self.color_button.setIcon(QIcon(swatch))
        self.color_button.setText(f"Цвет графика ({self.chart_color.upper()})…")

    def save(self):
        amounts = self.read_amounts()
        try:
            ratios = calculate_ratios(amounts)
        except ValueError as error:
            QMessageBox.warning(self, "Проверьте исходные данные", str(error))
            return

        self.show_results(ratios)
        values = {key: float(value) for key, value in {**amounts, **ratios}.items()}
        try:
            record_id = save_record(
                enterprise=self.enterprise.currentText(),
                year=self.year.value(),
                chart_color=self.chart_color,
                **values,
            )
        except SQLAlchemyError as error:
            QMessageBox.critical(self, "Ошибка сохранения", str(error))
            return

        self.status.setText(f"Запись №{record_id} сохранена.")
        self.record_saved.emit()
