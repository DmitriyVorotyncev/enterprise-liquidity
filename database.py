import os
import sys
from pathlib import Path

from sqlalchemy import Column, Float, Integer, String, create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker


if getattr(sys, "frozen", False):
    DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Harvest"
else:
    DATA_DIR = Path(__file__).resolve().parent

DATABASE_PATH = DATA_DIR / "harvest.db"
DEFAULT_COLOR = "#3276B1"
ENTERPRISES = ("Предприятие 1", "Предприятие 2", "Предприятие 3")

Base = declarative_base()
engine = create_engine(URL.create("sqlite", database=str(DATABASE_PATH)))
Session = sessionmaker(bind=engine)


class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True)
    enterprise = Column(String, nullable=False)
    year = Column(Integer, nullable=False)
    current_assets = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    short_term_investments = Column(Float, nullable=False)
    other_current_assets = Column(Float, nullable=False)
    short_term_liabilities = Column(Float, nullable=False)
    deferred_income = Column(Float, nullable=False)
    provisions = Column(Float, nullable=False)
    absolute_ratio = Column(Float, nullable=False)
    quick_ratio = Column(Float, nullable=False)
    current_ratio = Column(Float, nullable=False)
    chart_color = Column(String(7), nullable=False)


def init_db():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)


def save_record(**values):
    with Session.begin() as session:
        record = Record(**values)
        session.add(record)
        session.flush()
        return record.id


def get_years():
    with Session() as session:
        query = select(Record.year).distinct().order_by(Record.year.desc())
        return session.scalars(query).all()


def get_records(year=None, enterprise=None):
    query = select(Record).order_by(Record.year, Record.id)
    if year is not None:
        query = query.where(Record.year == year)
    if enterprise is not None:
        query = query.where(Record.enterprise == enterprise)
    with Session() as session:
        return session.scalars(query).all()
