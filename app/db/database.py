import os
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, String, Text, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL").replace("postgresql://", "postgresql+psycopg2://", 1))
Session = sessionmaker(engine)

class Base(DeclarativeBase):
    pass

class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    issue: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(50))
    severity: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30))
    ticket_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    answer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(engine)

def save_incident(state: dict) -> int:
    with Session() as s:
        inc = Incident(issue=state["issue"], category=state["category"],
                       severity=state["severity"], status=state["status"],
                       ticket_id=state.get("ticket_id"), answer=state["answer"])
        s.add(inc)
        s.commit()
        return inc.id