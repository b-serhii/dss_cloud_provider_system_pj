from dataclasses import dataclass

from app.services.dss_service import DSSService


@dataclass
class FakeEvaluation:
    criterion_id: int
    value: float


@dataclass
class FakeCriterion:
    id: int
    name: str
    criterion_type: str
    weight: float


@dataclass
class FakeAlternative:
    id: int
    name: str
    evaluations: list


@dataclass
class FakeProblem:
    criteria: list
    alternatives: list



def build_problem() -> FakeProblem:
    criteria = [
        FakeCriterion(1, "Cost", "minimize", 0.4),
        FakeCriterion(2, "Performance", "maximize", 0.6),
    ]
    alternatives = [
        FakeAlternative(1, "A", [FakeEvaluation(1, 100), FakeEvaluation(2, 8)]),
        FakeAlternative(2, "B", [FakeEvaluation(1, 85), FakeEvaluation(2, 7)]),
        FakeAlternative(3, "C", [FakeEvaluation(1, 120), FakeEvaluation(2, 8.2)]),
    ]
    return FakeProblem(criteria=criteria, alternatives=alternatives)



def test_weighted_sum_returns_sorted_ranking() -> None:
    ranking = DSSService().rank_weighted_sum(build_problem())
    assert ranking[0].alternative_name == "A"
    assert ranking[-1].alternative_name == "C"
    assert ranking[0].score >= ranking[1].score >= ranking[2].score



def test_topsis_returns_sorted_ranking() -> None:
    ranking = DSSService().rank_topsis(build_problem())
    assert ranking[0].alternative_name == "A"
    assert ranking[0].score >= ranking[1].score >= ranking[2].score
