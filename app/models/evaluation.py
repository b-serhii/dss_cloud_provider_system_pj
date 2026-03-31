from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Evaluation(Base):
    __tablename__ = "evaluations"
    __table_args__ = (
        UniqueConstraint("alternative_id", "criterion_id", name="uq_alternative_criterion"),
        CheckConstraint("value >= 0", name="ck_evaluation_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    alternative_id: Mapped[int] = mapped_column(ForeignKey("alternatives.id", ondelete="CASCADE"))
    criterion_id: Mapped[int] = mapped_column(ForeignKey("criteria.id", ondelete="CASCADE"))
    value: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False)

    alternative: Mapped["Alternative"] = relationship(back_populates="evaluations")
    criterion: Mapped["Criterion"] = relationship(back_populates="evaluations")
