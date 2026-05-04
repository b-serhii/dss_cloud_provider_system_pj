from sqlalchemy import Column, Integer, String, Float, ForeignKey, Boolean
from app.db import Base


class Problem(Base):
    __tablename__ = "problems"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, default="")


class Alternative(Base):
    __tablename__ = "alternatives"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)


class Criterion(Base):
    __tablename__ = "criteria"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    weight = Column(Float, default=1.0)
    type = Column(String, default="maximize")  # maximize / minimize
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)
    threshold = Column(Float, nullable=True)
    threshold_operator = Column(String, default="")  # >=, <=, >, <, =


class Evaluation(Base):
    __tablename__ = "evaluations"
    id = Column(Integer, primary_key=True)
    value = Column(Float, default=0.0)
    alternative_id = Column(Integer, ForeignKey("alternatives.id"), nullable=False)
    criterion_id = Column(Integer, ForeignKey("criteria.id"), nullable=False)


class ExpertScore(Base):
    __tablename__ = "expert_scores"
    id = Column(Integer, primary_key=True)
    expert = Column(String, default="Експерт")
    value = Column(Float, default=0.0)
    alternative_name = Column(String, nullable=False)
    criterion_name = Column(String, nullable=False)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)


class Rule(Base):
    __tablename__ = "rules"
    id = Column(Integer, primary_key=True)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)
    criterion_id = Column(Integer, ForeignKey("criteria.id"), nullable=False)
    operator = Column(String, default=">")
    value = Column(Float, default=0.0)
    action = Column(String, default="reject")  # reject / penalty / bonus
    percent = Column(Float, default=20.0)
    is_active = Column(Boolean, default=True)


class Vote(Base):
    __tablename__ = "votes"
    id = Column(Integer, primary_key=True)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)
    voter = Column(String, default="Голос")
    criterion_name = Column(String, nullable=False)
    rank = Column(Float, default=1.0)
    points = Column(Float, default=0.0)
    approved = Column(Boolean, default=False)
