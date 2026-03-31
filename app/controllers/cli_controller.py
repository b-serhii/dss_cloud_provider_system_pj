from __future__ import annotations

from rich.console import Console

from app.data.repositories import AlternativeRepository, CriterionRepository, EvaluationRepository, ProblemRepository
from app.db import get_session, init_db
from app.services.dss_service import DSSService
from app.services.explanation_service import ExplanationService
from app.services.seed_service import SeedService
from app.utils.formatters import bar, build_table
from app.utils.validators import validate_criterion_type, validate_non_empty, validate_positive_float

console = Console()


class CLIController:
    def __init__(self) -> None:
        self.dss_service = DSSService()

    def run(self) -> None:
        while True:
            self._print_menu()
            choice = input("Оберіть дію: ").strip()
            actions = {
                "1": self.init_database,
                "2": self.seed_demo,
                "3": self.show_problems,
                "4": self.add_problem,
                "5": self.add_criterion,
                "6": self.add_alternative,
                "7": self.add_evaluation,
                "8": self.show_matrix,
                "9": self.rank_weighted_sum,
                "10": self.rank_topsis,
                "11": self.explain_best,
                "0": self.exit_program,
            }
            action = actions.get(choice)
            if action is None:
                console.print("[red]Невідома команда.[/red]")
                continue
            try:
                action()
            except SystemExit:
                raise
            except Exception as exc:
                console.print(f"[red]Помилка:[/red] {exc}")

    @staticmethod
    def _print_menu() -> None:
        console.print("\n[bold cyan]=== СППР: багатокритеріальний вибір альтернатив ===[/bold cyan]")
        console.print("1. Ініціалізувати базу даних (скинути схему та створити заново)")
        console.print("2. Завантажити демо-дані")
        console.print("3. Показати задачі")
        console.print("4. Додати задачу")
        console.print("5. Додати критерій")
        console.print("6. Додати альтернативу")
        console.print("7. Додати / оновити оцінку")
        console.print("8. Показати матрицю оцінювання")
        console.print("9. Розрахувати рейтинг (Weighted Sum)")
        console.print("10. Розрахувати рейтинг (TOPSIS)")
        console.print("11. Пояснити найкращу альтернативу")
        console.print("0. Вийти")

    def init_database(self) -> None:
        init_db(reset=True)
        console.print("[green]Схему БД успішно створено заново. Старі конфліктні таблиці прибрані.[/green]")

    def seed_demo(self) -> None:
        with get_session() as session:
            SeedService(session).seed_demo_data()
        console.print("[green]Демо-дані готові.[/green]")

    def show_problems(self) -> None:
        with get_session() as session:
            problems = ProblemRepository(session).list_all()
        rows = [[p.id, p.name, p.description] for p in problems] or [["-", "Немає даних", "-"]]
        console.print(build_table("Список задач", ["ID", "Назва", "Опис"], rows))

    def add_problem(self) -> None:
        name = validate_non_empty(input("Назва задачі: "), "Назва задачі")
        description = validate_non_empty(input("Опис задачі: "), "Опис задачі")
        with get_session() as session:
            problem = ProblemRepository(session).create(name, description)
            problem_id = problem.id
        console.print(f"[green]Задачу створено. ID = {problem_id}[/green]")

    def add_criterion(self) -> None:
        self.show_problems()
        problem_id = int(input("ID задачі: ").strip())
        name = validate_non_empty(input("Назва критерію: "), "Назва критерію")
        criterion_type = validate_criterion_type(input("Тип (maximize/minimize): "))
        weight = validate_positive_float(input("Вага критерію: "))
        unit = input("Одиниця виміру: ").strip() or "бал"
        with get_session() as session:
            criterion = CriterionRepository(session).create(problem_id, name, criterion_type, weight, unit)
            criterion_id = criterion.id
        console.print(f"[green]Критерій додано. ID = {criterion_id}[/green]")

    def add_alternative(self) -> None:
        self.show_problems()
        problem_id = int(input("ID задачі: ").strip())
        name = validate_non_empty(input("Назва альтернативи: "), "Назва альтернативи")
        description = validate_non_empty(input("Опис альтернативи: "), "Опис альтернативи")
        with get_session() as session:
            alternative = AlternativeRepository(session).create(problem_id, name, description)
            alternative_id = alternative.id
        console.print(f"[green]Альтернативу додано. ID = {alternative_id}[/green]")

    def add_evaluation(self) -> None:
        problem = self._select_problem_with_data()
        console.print(build_table(
            f"Критерії задачі: {problem.name}",
            ["ID", "Назва", "Тип", "Вага", "Одиниця"],
            [[c.id, c.name, c.criterion_type, c.weight, c.unit] for c in sorted(problem.criteria, key=lambda x: x.id)],
        ))
        console.print(build_table(
            f"Альтернативи задачі: {problem.name}",
            ["ID", "Назва", "Опис"],
            [[a.id, a.name, a.description] for a in sorted(problem.alternatives, key=lambda x: x.id)],
        ))
        alternative_id = int(input("ID альтернативи: ").strip())
        criterion_id = int(input("ID критерію: ").strip())
        value = validate_positive_float(input("Оцінка: "))
        with get_session() as session:
            EvaluationRepository(session).upsert(alternative_id, criterion_id, value)
        console.print("[green]Оцінку збережено.[/green]")

    def show_matrix(self) -> None:
        problem = self._select_problem_with_data()
        criteria = sorted(problem.criteria, key=lambda c: c.id)
        header = ["Альтернатива"] + [f"{c.name}\n({c.criterion_type})" for c in criteria]
        rows = []
        for alternative in sorted(problem.alternatives, key=lambda x: x.id):
            values_map = {evaluation.criterion_id: float(evaluation.value) for evaluation in alternative.evaluations}
            rows.append([alternative.name] + [str(values_map.get(c.id, "-")) for c in criteria])
        console.print(build_table(f"Матриця оцінювання: {problem.name}", header, rows))

    def rank_weighted_sum(self) -> None:
        problem = self._select_problem_with_data()
        ranking = self.dss_service.rank_weighted_sum(problem)
        self._print_ranking("Weighted Sum", ranking)

    def rank_topsis(self) -> None:
        problem = self._select_problem_with_data()
        ranking = self.dss_service.rank_topsis(problem)
        self._print_ranking("TOPSIS", ranking)

    def explain_best(self) -> None:
        problem = self._select_problem_with_data()
        method = input("Оберіть метод (1 = Weighted Sum, 2 = TOPSIS): ").strip()
        if method == "2":
            ranking = self.dss_service.rank_topsis(problem)
            explanation = ExplanationService.build_explanation(ranking, "TOPSIS")
        else:
            ranking = self.dss_service.rank_weighted_sum(problem)
            explanation = ExplanationService.build_explanation(ranking, "Weighted Sum")
        console.print(f"\n[bold green]Пояснення:[/bold green] {explanation}")

    def _select_problem_with_data(self):
        self.show_problems()
        problem_id = int(input("Введіть ID задачі: ").strip())
        with get_session() as session:
            problem = ProblemRepository(session).get_by_id(problem_id)
            if problem is None:
                raise ValueError("Задачу не знайдено.")
            return problem

    def _print_ranking(self, title: str, ranking) -> None:
        rows = [[index, item.alternative_name, f"{item.score:.4f}", bar(item.score)] for index, item in enumerate(ranking, start=1)]
        console.print(build_table(f"Рейтинг альтернатив — {title}", ["Місце", "Альтернатива", "Бал", "Візуалізація"], rows))
        console.print(f"[bold yellow]Найкраща альтернатива:[/bold yellow] {ranking[0].alternative_name}")

    @staticmethod
    def exit_program() -> None:
        raise SystemExit
