from __future__ import annotations

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class DecisionProblem(Base):
    __tablename__ = "decision_problems"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    criteria: Mapped[list["Criterion"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )
    alternatives: Mapped[list["Alternative"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )
