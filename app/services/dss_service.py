from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Any


@dataclass(slots=True)
class RankedAlternative:
    alternative_id: int
    alternative_name: str
    score: float
    details: dict[str, float]


class DSSService:
    @staticmethod
    def validate_problem_data(problem: Any) -> None:
        if not problem.criteria:
            raise ValueError("У задачі немає критеріїв.")
        if not problem.alternatives:
            raise ValueError("У задачі немає альтернатив.")

        criteria_ids = {criterion.id for criterion in problem.criteria}
        total_weight = sum(float(criterion.weight) for criterion in problem.criteria)
        if total_weight <= 0:
            raise ValueError("Сума ваг критеріїв повинна бути більшою за нуль.")

        for alternative in problem.alternatives:
            alt_criteria_ids = {evaluation.criterion_id for evaluation in alternative.evaluations}
            missing = criteria_ids - alt_criteria_ids
            if missing:
                raise ValueError(f"Для альтернативи '{alternative.name}' не вистачає оцінок за всіма критеріями.")

    @staticmethod
    def _normalized_weights(problem: Any) -> dict[int, float]:
        total_weight = sum(float(criterion.weight) for criterion in problem.criteria)
        return {criterion.id: float(criterion.weight) / total_weight for criterion in problem.criteria}

    @staticmethod
    def _matrix(problem: Any) -> tuple[list[Any], list[Any], dict[int, dict[int, float]]]:
        alternatives = sorted(list(problem.alternatives), key=lambda item: item.id)
        criteria = sorted(list(problem.criteria), key=lambda item: item.id)
        matrix = {
            alternative.id: {evaluation.criterion_id: float(evaluation.value) for evaluation in alternative.evaluations}
            for alternative in alternatives
        }
        return alternatives, criteria, matrix

    def rank_weighted_sum(self, problem: Any) -> list[RankedAlternative]:
        self.validate_problem_data(problem)
        alternatives, criteria, matrix = self._matrix(problem)
        weights = self._normalized_weights(problem)

        normalized_by_criterion: dict[int, dict[int, float]] = {}
        for criterion in criteria:
            values = [matrix[alt.id][criterion.id] for alt in alternatives]
            max_value = max(values)
            min_value = min(values)
            normalized_by_criterion[criterion.id] = {}
            for alt in alternatives:
                raw = matrix[alt.id][criterion.id]
                if criterion.criterion_type == "maximize":
                    normalized = raw / max_value if max_value else 0.0
                else:
                    normalized = min_value / raw if raw else 0.0
                normalized_by_criterion[criterion.id][alt.id] = normalized

        ranking: list[RankedAlternative] = []
        for alt in alternatives:
            details: dict[str, float] = {}
            score = 0.0
            for criterion in criteria:
                contribution = normalized_by_criterion[criterion.id][alt.id] * weights[criterion.id]
                details[criterion.name] = contribution
                score += contribution
            ranking.append(RankedAlternative(alt.id, alt.name, round(score, 6), details))

        return sorted(ranking, key=lambda item: item.score, reverse=True)

    def rank_topsis(self, problem: Any) -> list[RankedAlternative]:
        self.validate_problem_data(problem)
        alternatives, criteria, matrix = self._matrix(problem)
        weights = self._normalized_weights(problem)

        denom = {criterion.id: sqrt(sum(matrix[alt.id][criterion.id] ** 2 for alt in alternatives)) for criterion in criteria}
        weighted_matrix: dict[int, dict[int, float]] = {alt.id: {} for alt in alternatives}
        for alt in alternatives:
            for criterion in criteria:
                normalized = matrix[alt.id][criterion.id] / denom[criterion.id] if denom[criterion.id] else 0.0
                weighted_matrix[alt.id][criterion.id] = normalized * weights[criterion.id]

        ideal_best: dict[int, float] = {}
        ideal_worst: dict[int, float] = {}
        for criterion in criteria:
            values = [weighted_matrix[alt.id][criterion.id] for alt in alternatives]
            if criterion.criterion_type == "maximize":
                ideal_best[criterion.id] = max(values)
                ideal_worst[criterion.id] = min(values)
            else:
                ideal_best[criterion.id] = min(values)
                ideal_worst[criterion.id] = max(values)

        ranking: list[RankedAlternative] = []
        for alt in alternatives:
            distance_best = sqrt(sum((weighted_matrix[alt.id][criterion.id] - ideal_best[criterion.id]) ** 2 for criterion in criteria))
            distance_worst = sqrt(sum((weighted_matrix[alt.id][criterion.id] - ideal_worst[criterion.id]) ** 2 for criterion in criteria))
            closeness = distance_worst / (distance_best + distance_worst) if (distance_best + distance_worst) else 0.0
            details = {criterion.name: weighted_matrix[alt.id][criterion.id] for criterion in criteria}
            ranking.append(RankedAlternative(alt.id, alt.name, round(closeness, 6), details))

        return sorted(ranking, key=lambda item: item.score, reverse=True)
