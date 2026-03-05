"""
Database models for Dental AI Receptionist
"""

import os
from datetime import datetime
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

Base = declarative_base()

# Database connection
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./dental_ai.db")
engine = create_async_engine(DATABASE_URL, poolclass=NullPool)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Database:
    def __init__(self):
        self.engine = engine
        self.session_maker = async_session

    async def connect(self):
        """Create database tables"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def disconnect(self):
        """Close database connection"""
        await self.engine.dispose()

    async def is_connected(self):
        """Check if database is connected"""
        try:
            async with self.session_maker() as session:
                await session.execute("SELECT 1")
            return True
        except Exception:
            return False

db = Database()

class CallLog(Base):
    __tablename__ = "call_logs"

    id = Column(Integer, primary_key=True)
    call_id = Column(String(100), unique=True, index=True)
    from_number = Column(String(20))
    to_number = Column(String(20))
    direction = Column(String(20))
    status = Column(String(20))
    transcript = Column(Text, nullable=True)
    intent = Column(JSON, nullable=True)
    escalated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @classmethod
    async def create(cls, **kwargs):
        async with db.session_maker() as session:
            log = cls(**kwargs)
            session.add(log)
            await session.commit()
            return log

    @classmethod
    async def update(cls, call_id, **kwargs):
        async with db.session_maker() as session:
            result = await session.execute(
                session.query(cls).filter(cls.call_id == call_id)
            )
            log = result.scalar_one_or_none()
            if log:
                for key, value in kwargs.items():
                    setattr(log, key, value)
                log.updated_at = datetime.utcnow()
                await session.commit()
                return log
        return None

    @classmethod
    async def count(cls, **filters):
        async with db.session_maker() as session:
            query = session.query(cls)
            for key, value in filters.items():
                query = query.filter(getattr(cls, key) == value)
            result = await session.execute(query.count())
            return result.scalar()

class DMLog(Base):
    __tablename__ = "dm_logs"

    id = Column(Integer, primary_key=True)
    platform = Column(String(20))
    sender_id = Column(String(100))
    recipient_id = Column(String(100), nullable=True)
    message = Column(Text)
    response = Column(Text, nullable=True)
    intent = Column(JSON, nullable=True)
    escalated = Column(Boolean, default=False)
    timestamp = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    @classmethod
    async def create(cls, **kwargs):
        async with db.session_maker() as session:
            log = cls(**kwargs)
            session.add(log)
            await session.commit()
            return log

    @classmethod
    async def count(cls, **filters):
        async with db.session_maker() as session:
            query = session.query(cls)
            for key, value in filters.items():
                query = query.filter(getattr(cls, key) == value)
            result = await session.execute(query.count())
            return result.scalar()

class AppointmentRequest(Base):
    __tablename__ = "appointment_requests"

    id = Column(Integer, primary_key=True)
    contact_id = Column(String(100))
    patient_id = Column(String(100), nullable=True)
    appointment_type = Column(String(50))
    location = Column(String(50))
    preferred_time = Column(String(100), nullable=True)
    status = Column(String(20))  # pending, booked, cancelled
    appointment_id = Column(String(100), nullable=True)
    metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @classmethod
    async def create(cls, **kwargs):
        async with db.session_maker() as session:
            request = cls(**kwargs)
            session.add(request)
            await session.commit()
            return request

    @classmethod
    async def update(cls, request_id, **kwargs):
        async with db.session_maker() as session:
            result = await session.execute(
                session.query(cls).filter(cls.id == request_id)
            )
            request = result.scalar_one_or_none()
            if request:
                for key, value in kwargs.items():
                    setattr(request, key, value)
                request.updated_at = datetime.utcnow()
                await session.commit()
                return request
        return None

    @classmethod
    async def count(cls, **filters):
        async with db.session_maker() as session:
            query = session.query(cls)
            for key, value in filters.items():
                query = query.filter(getattr(cls, key) == value)
            result = await session.execute(query.count())
            return result.scalar()

class EscalationLog(Base):
    __tablename__ = "escalation_logs"

    id = Column(Integer, primary_key=True)
    channel = Column(String(20))  # voice, dm
    contact_id = Column(String(100))
    reason = Column(String(200))
    context = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    @classmethod
    async def create(cls, **kwargs):
        async with db.session_maker() as session:
            log = cls(**kwargs)
            session.add(log)
            await session.commit()
            return log