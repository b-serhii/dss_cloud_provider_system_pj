from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Criterion(Base):
    __tablename__ = "criteria"
    __table_args__ = (
        CheckConstraint("criterion_type in ('maximize', 'minimize')", name="ck_criterion_type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("decision_problems.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    criterion_type: Mapped[str] = mapped_column(String(20), nullable=False)
    weight: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), default="points")

    problem: Mapped["DecisionProblem"] = relationship(back_populates="criteria")
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="criterion", cascade="all, delete-orphan"
    )
