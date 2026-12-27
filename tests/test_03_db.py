import sqlite3
from contextlib import closing

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

import database


def test_save_writes_record_to_sqlite(filled_tab, tmp_path, monkeypatch):
    db_path = tmp_path / "harvest.db"
    engine = create_engine(URL.create("sqlite", database=str(db_path)))
    monkeypatch.setattr(database, "DATABASE_PATH", db_path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "Session", sessionmaker(bind=engine))
    filled_tab.enterprise.setCurrentIndex(1)
    filled_tab.year.setValue(2024)

    try:
        database.init_db()
        filled_tab.save()
        with closing(sqlite3.connect(db_path)) as connection:
            rows = connection.execute(
                "SELECT enterprise, year, current_assets, cash, short_term_investments, "
                "other_current_assets, short_term_liabilities, deferred_income, provisions, "
                "absolute_ratio, quick_ratio, current_ratio, chart_color FROM records"
            ).fetchall()
    finally:
        engine.dispose()

    assert rows == [
        ("Предприятие 2", 2024, 1600, 160, 80, 400, 1000, 100, 100,
         0.3, 0.8, 2.0, database.DEFAULT_COLOR),
    ]
