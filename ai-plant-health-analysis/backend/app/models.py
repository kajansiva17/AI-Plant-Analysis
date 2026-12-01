from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Person(Base):
    __tablename__ = "people"
    __table_args__ = (UniqueConstraint("email_key", name="uq_people_email_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    email_key: Mapped[str] = mapped_column(String(254), nullable=False)
    plants: Mapped[list["Plant"]] = relationship(back_populates="person", passive_deletes=True)

    @property
    def plant_count(self) -> int:
        return len(self.plants)


class Plant(Base):
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    person_id: Mapped[int | None] = mapped_column(ForeignKey("people.id", ondelete="SET NULL"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    location: Mapped[str | None] = mapped_column(String(150), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    person: Mapped[Person | None] = relationship(back_populates="plants")
    checks: Mapped[list["PlantCheck"]] = relationship(back_populates="plant", passive_deletes=True)

    @property
    def owner_name(self) -> str | None:
        return self.person.name if self.person else None


class PlantCheck(Base):
    __tablename__ = "plant_checks"
    __table_args__ = (Index("ix_plant_checks_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plant_id: Mapped[int | None] = mapped_column(ForeignKey("plants.id", ondelete="SET NULL"), nullable=True, index=True)
    plant_name: Mapped[str] = mapped_column(String(100), nullable=False)
    plant_type: Mapped[str] = mapped_column(String(50), nullable=False)
    location: Mapped[str | None] = mapped_column(String(150), nullable=True)
    symptom: Mapped[str] = mapped_column(Text, nullable=False)
    image_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    image_data: Mapped[bytes | None] = mapped_column(
        LargeBinary().with_variant(mysql.LONGBLOB, "mysql"), nullable=True, deferred=True
    )
    image_mime: Mapped[str | None] = mapped_column(String(50), nullable=True)
    possible_issue: Mapped[str] = mapped_column(String(500), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    care_suggestions: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    expert_advice: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    plant: Mapped[Plant | None] = relationship(back_populates="checks")
