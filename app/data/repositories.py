from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.alternative import Alternative
from app.models.criterion import Criterion
from app.models.decision_problem import DecisionProblem
from app.models.evaluation import Evaluation


class ProblemRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, name: str, description: str) -> DecisionProblem:
        problem = DecisionProblem(name=name, description=description)
        self.session.add(problem)
        self.session.flush()
        return problem

    def list_all(self) -> list[DecisionProblem]:
        stmt = select(DecisionProblem).order_by(DecisionProblem.id)
        return list(self.session.scalars(stmt))

    def exists_by_name(self, name: str) -> bool:
        stmt = select(DecisionProblem.id).where(DecisionProblem.name == name)
        return self.session.scalar(stmt) is not None

    def get_by_id(self, problem_id: int) -> DecisionProblem | None:
        stmt = (
            select(DecisionProblem)
            .where(DecisionProblem.id == problem_id)
            .options(
                selectinload(DecisionProblem.criteria),
                selectinload(DecisionProblem.alternatives).selectinload(Alternative.evaluations),
            )
        )
        return self.session.scalar(stmt)


class CriterionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, problem_id: int, name: str, criterion_type: str, weight: float, unit: str) -> Criterion:
        criterion = Criterion(
            problem_id=problem_id,
            name=name,
            criterion_type=criterion_type,
            weight=weight,
            unit=unit,
        )
        self.session.add(criterion)
        self.session.flush()
        return criterion

    def list_by_problem(self, problem_id: int) -> list[Criterion]:
        stmt = select(Criterion).where(Criterion.problem_id == problem_id).order_by(Criterion.id)
        return list(self.session.scalars(stmt))

    def get_by_id(self, criterion_id: int) -> Criterion | None:
        stmt = select(Criterion).where(Criterion.id == criterion_id)
        return self.session.scalar(stmt)


class AlternativeRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, problem_id: int, name: str, description: str) -> Alternative:
        alternative = Alternative(problem_id=problem_id, name=name, description=description)
        self.session.add(alternative)
        self.session.flush()
        return alternative

    def list_by_problem(self, problem_id: int) -> list[Alternative]:
        stmt = (
            select(Alternative)
            .where(Alternative.problem_id == problem_id)
            .options(selectinload(Alternative.evaluations))
            .order_by(Alternative.id)
        )
        return list(self.session.scalars(stmt))

    def get_by_id(self, alternative_id: int) -> Alternative | None:
        stmt = select(Alternative).where(Alternative.id == alternative_id)
        return self.session.scalar(stmt)


class EvaluationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert(self, alternative_id: int, criterion_id: int, value: float) -> Evaluation:
        stmt = select(Evaluation).where(
            Evaluation.alternative_id == alternative_id,
            Evaluation.criterion_id == criterion_id,
        )
        evaluation = self.session.scalar(stmt)
        if evaluation is None:
            evaluation = Evaluation(alternative_id=alternative_id, criterion_id=criterion_id, value=value)
            self.session.add(evaluation)
        else:
            evaluation.value = value
        self.session.flush()
        return evaluation

    def list_by_problem(self, problem_id: int) -> list[Evaluation]:
        stmt = (
            select(Evaluation)
            .join(Alternative, Evaluation.alternative_id == Alternative.id)
            .where(Alternative.problem_id == problem_id)
            .options(selectinload(Evaluation.criterion), selectinload(Evaluation.alternative))
            .order_by(Evaluation.id)
        )
        return list(self.session.scalars(stmt))
