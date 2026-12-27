from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from sqlalchemy.exc import SQLAlchemyError

from database import ENTERPRISES, get_records, get_years


COEFFICIENTS = (
    ("absolute_ratio", "Абсолютная"),
    ("quick_ratio", "Промежуточная"),
    ("current_ratio", "Текущая"),
)
BALANCE = (
    ("current_assets", "Оборотные активы"),
    ("short_term_liabilities", "Краткосрочные обязательства"),
)
HATCHES = ("", "//", "..")


class ChartTab(QWidget):
    def __init__(self, window_title):
        super().__init__()
        self.window_title = window_title
        self.bars = {}

        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        layout.addLayout(filters)

        self.chart_type = QComboBox()
        self.chart_type.addItems(("Коэффициенты", "Активы и обязательства"))
        filters.addWidget(QLabel("Тип графика"))
        filters.addWidget(self.chart_type, 1)

        self.enterprise = QComboBox()
        self.enterprise.addItem("Все предприятия", None)
        for enterprise in ENTERPRISES:
            self.enterprise.addItem(enterprise, enterprise)
        filters.addWidget(QLabel("Предприятие"))
        filters.addWidget(self.enterprise, 1)

        self.year = QComboBox()
        filters.addWidget(QLabel("Год"))
        filters.addWidget(self.year)

        button = QPushButton("График")
        button.clicked.connect(self.draw_chart)
        filters.addWidget(button)

        self.figure = Figure(layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.axes = self.figure.add_subplot()
        layout.addWidget(self.canvas, 1)
        self.canvas.mpl_connect("motion_notify_event", self.on_motion)
        self.canvas.mpl_connect("figure_leave_event", self.on_leave)
        self.canvas.mpl_connect("button_press_event", self.on_click)

        self.refresh_years()
        self.draw_chart()

    def refresh_years(self):
        selected = self.year.currentData()
        self.year.clear()
        self.year.addItem("Все годы", None)
        for year in get_years():
            self.year.addItem(str(year), year)
        index = self.year.findData(selected)
        self.year.setCurrentIndex(max(0, index))

    def show_message(self, message):
        self.axes.set_axis_off()
        self.axes.text(
            0.5, 0.5, message, ha="center", va="center",
            transform=self.axes.transAxes,
        )
        self.canvas.draw_idle()

    def draw_chart(self):
        self.axes.clear()
        self.axes.set_axis_on()
        self.bars.clear()
        self.canvas.unsetCursor()
        self.window().setWindowTitle(self.window_title)
        year = self.year.currentData()
        enterprise = self.enterprise.currentData()
        try:
            records = get_records(year, enterprise)
        except SQLAlchemyError:
            self.show_message("Не удалось прочитать данные из базы.")
            return

        if not records:
            self.show_message("По выбранным фильтрам нет сохранённых записей.")
            return

        is_ratio = self.chart_type.currentIndex() == 0
        series = COEFFICIENTS if is_ratio else BALANCE
        width = 0.78 / len(series)
        for index, (field, label) in enumerate(series):
            offset = (index - (len(series) - 1) / 2) * width
            container = self.axes.bar(
                [position + offset for position in range(len(records))],
                [getattr(record, field) for record in records],
                width=width,
                color=[record.chart_color for record in records],
                edgecolor="#333333",
                linewidth=0.8,
                hatch=HATCHES[index],
            )
            for bar, record in zip(container, records):
                self.bars[bar] = (record, label, is_ratio)

        self.axes.set_xticks(
            range(len(records)),
            [f"{record.enterprise}\n{record.year}, №{record.id}" for record in records],
            rotation=30 if len(records) > 5 else 0,
            ha="right" if len(records) > 5 else "center",
        )
        self.axes.set_ylabel("Коэффициент" if is_ratio else "Сумма, руб.")
        self.axes.set_title(f"{self.chart_type.currentText()} • {year or 'все годы'}")
        self.axes.set_ylim(bottom=0)
        self.axes.set_axisbelow(True)
        self.axes.grid(axis="y", alpha=0.25)
        self.axes.legend(handles=[
            Patch(facecolor="white", edgecolor="#333333", hatch=HATCHES[index], label=label)
            for index, (_, label) in enumerate(series)
        ])
        self.canvas.draw_idle()

    def bar_at(self, event):
        if event.inaxes is not self.axes:
            return None
        for bar in self.bars:
            if bar.contains(event)[0]:
                return bar
            # Столбец с нулевой высотой доступен по линии основания.
            if bar.get_height() == 0:
                bounds = bar.get_window_extent()
                if bounds.xmin <= event.x <= bounds.xmax and abs(event.y - bounds.ymin) <= 4:
                    return bar
        return None

    def on_motion(self, event):
        if self.bar_at(event) is None:
            self.canvas.unsetCursor()
        else:
            self.canvas.setCursor(Qt.PointingHandCursor)

    def on_leave(self, event):
        self.canvas.unsetCursor()

    def on_click(self, event):
        if event.button != 1:
            return
        bar = self.bar_at(event)
        if bar is None:
            return
        record, label, is_ratio = self.bars[bar]
        if is_ratio:
            value = f"{bar.get_height():.4f}".replace(".", ",")
        else:
            value = f"{bar.get_height():,.2f}".replace(",", " ").replace(".", ",") + " руб."
        self.window().setWindowTitle(
            f"{record.enterprise}, {record.year}, запись №{record.id} — {label}: {value}"
        )
