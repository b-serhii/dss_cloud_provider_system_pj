from __future__ import annotations

from app.services.dss_service import RankedAlternative


class ExplanationService:
    @staticmethod
    def build_explanation(ranking: list[RankedAlternative], method_name: str) -> str:
        if not ranking:
            return "Немає даних для пояснення."

        best = ranking[0]
        top_factors = sorted(best.details.items(), key=lambda item: item[1], reverse=True)
        strong = ", ".join(f"{name} ({value:.3f})" for name, value in top_factors[:3])
        weak = ", ".join(f"{name} ({value:.3f})" for name, value in top_factors[-2:])
        return (
            f"За методом {method_name} найкращою альтернативою стала '{best.alternative_name}' з підсумковим балом "
            f"{best.score:.4f}. Найбільший позитивний внесок дали критерії: {strong}. Найслабші місця цієї "
            f"альтернативи: {weak}. Тобто система не просто обрала лідера, а й показала, чому саме він випередив інших."
        )
