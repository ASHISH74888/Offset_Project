from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uuid
import datetime

from sqlalchemy import (
    create_engine,
    Column,
    String,
    Integer,
    DateTime,
    JSON,
    ForeignKey,
    func,
    select,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from sqlalchemy.exc import IntegrityError

DATABASE_URL = "sqlite:///./offset.db" 
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Record(Base):
    __tablename__ = "records"
    id = Column(String, primary_key=True)
    project_name = Column(String, nullable=False)
    registry = Column(String, nullable=False)
    vintage = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False)
    serial_number = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime, default=func.now())


class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    record_id = Column(String, ForeignKey("records.id"), nullable=False, index=True)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=func.now())

    record = relationship("Record", backref="events")


Base.metadata.create_all(bind=engine)


app = FastAPI(title="Offset — Credit Ledger Prototype")


class RecordIn(BaseModel):
    project_name: str
    registry: str
    vintage: int
    quantity: int
    serial_number: str


class EventOut(BaseModel):
    id: int
    event_type: str
    payload: Optional[Dict[str, Any]]
    created_at: datetime.datetime


class RecordOut(BaseModel):
    id: str
    project_name: str
    registry: str
    vintage: int
    quantity: int
    serial_number: str
    created_at: datetime.datetime
    events: List[EventOut] = []


NAMESPACE_UUID = uuid.UUID("12345678-1234-5678-1234-567812345678")


def canonical_key(payload: RecordIn) -> str:
    return "|".join(
        [
            payload.project_name.strip().lower(),
            payload.registry.strip().lower(),
            str(payload.vintage),
            str(payload.quantity),
            payload.serial_number.strip().upper(),
        ]
    )


def deterministic_id(payload: RecordIn) -> str:
    return str(uuid.uuid5(NAMESPACE_UUID, canonical_key(payload)))


def events_for_record(session, record_id: str):
    q = select(Event).where(Event.record_id == record_id).order_by(Event.id)
    rows = session.execute(q).scalars().all()
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "payload": e.payload,
            "created_at": e.created_at,
        }
        for e in rows
    ]


@app.post("/records", response_model=RecordOut)
def create_record(payload: RecordIn):
    rid = deterministic_id(payload)
    session = SessionLocal()
    try:
        existing = session.get(Record, rid)
        if existing:
            return {
                "id": existing.id,
                "project_name": existing.project_name,
                "registry": existing.registry,
                "vintage": existing.vintage,
                "quantity": existing.quantity,
                "serial_number": existing.serial_number,
                "created_at": existing.created_at,
                "events": events_for_record(session, rid),
            }

        rec = Record(
            id=rid,
            project_name=payload.project_name.strip(),
            registry=payload.registry.strip(),
            vintage=payload.vintage,
            quantity=payload.quantity,
            serial_number=payload.serial_number.strip().upper(),
        )
        ev = Event(record_id=rid, event_type="created", payload=payload.dict())

        session.add_all([rec, ev])
        session.commit()  

        return {
            "id": rec.id,
            "project_name": rec.project_name,
            "registry": rec.registry,
            "vintage": rec.vintage,
            "quantity": rec.quantity,
            "serial_number": rec.serial_number,
            "created_at": rec.created_at,
            "events": events_for_record(session, rid),
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@app.post("/records/{record_id}/retire", response_model=RecordOut)
def retire_record(record_id: str):
    session = SessionLocal()
    try:
        with session.begin():
            q = select(Record).where(Record.id == record_id).with_for_update()
            rec = session.execute(q).scalar_one_or_none()
            if not rec:
                raise HTTPException(status_code=404, detail="record not found")

            existing_retire = (
                session.execute(
                    select(Event).where(
                        Event.record_id == record_id, Event.event_type == "retire"
                    )
                )
                .scalars()
                .first()
            )
            if existing_retire:
                return {
                    "id": rec.id,
                    "project_name": rec.project_name,
                    "registry": rec.registry,
                    "vintage": rec.vintage,
                    "quantity": rec.quantity,
                    "serial_number": rec.serial_number,
                    "created_at": rec.created_at,
                    "events": events_for_record(session, record_id),
                }

            retire_payload = {"retired_at": datetime.datetime.utcnow().isoformat()}
            ev = Event(record_id=record_id, event_type="retire", payload=retire_payload)
            session.add(ev)

        rec = session.get(Record, record_id)
        return {
            "id": rec.id,
            "project_name": rec.project_name,
            "registry": rec.registry,
            "vintage": rec.vintage,
            "quantity": rec.quantity,
            "serial_number": rec.serial_number,
            "created_at": rec.created_at,
            "events": events_for_record(session, record_id),
        }
    finally:
        session.close()


@app.get("/records/{record_id}", response_model=RecordOut)
def get_record(record_id: str):
    session = SessionLocal()
    try:
        rec = session.get(Record, record_id)
        if not rec:
            raise HTTPException(status_code=404, detail="record not found")
        return {
            "id": rec.id,
            "project_name": rec.project_name,
            "registry": rec.registry,
            "vintage": rec.vintage,
            "quantity": rec.quantity,
            "serial_number": rec.serial_number,
            "created_at": rec.created_at,
            "events": events_for_record(session, record_id),
        }
    finally:
        session.close()

