from __future__ import annotations

from app.data.repositories import AlternativeRepository, CriterionRepository, EvaluationRepository, ProblemRepository


class SeedService:
    def __init__(self, session) -> None:
        self.problem_repo = ProblemRepository(session)
        self.criterion_repo = CriterionRepository(session)
        self.alternative_repo = AlternativeRepository(session)
        self.evaluation_repo = EvaluationRepository(session)

    def seed_demo_data(self) -> None:
        if self.problem_repo.exists_by_name("Вибір хмарного провайдера для веб-проєкту"):
            return

        self._seed_cloud_problem()
        self._seed_laptop_problem()
        self._seed_framework_problem()

    def _seed_cloud_problem(self) -> None:
        problem = self.problem_repo.create(
            "Вибір хмарного провайдера для веб-проєкту",
            "Порівняння AWS, Google Cloud, Azure, DigitalOcean та Hetzner Cloud за технічними і бізнес-критеріями.",
        )
        criteria = {
            "Вартість": self.criterion_repo.create(problem.id, "Вартість", "minimize", 0.22, "USD/міс"),
            "Продуктивність": self.criterion_repo.create(problem.id, "Продуктивність", "maximize", 0.20, "бал"),
            "Масштабованість": self.criterion_repo.create(problem.id, "Масштабованість", "maximize", 0.18, "бал"),
            "Простота адміністрування": self.criterion_repo.create(problem.id, "Простота адміністрування", "maximize", 0.12, "бал"),
            "Підтримка": self.criterion_repo.create(problem.id, "Підтримка", "maximize", 0.13, "бал"),
            "Надійність": self.criterion_repo.create(problem.id, "Надійність", "maximize", 0.10, "бал"),
            "Європейські дата-центри": self.criterion_repo.create(problem.id, "Європейські дата-центри", "maximize", 0.05, "бал"),
        }
        alternatives = {
            "AWS": self.alternative_repo.create(problem.id, "AWS", "Гнучка екосистема для складних і масштабованих систем."),
            "Google Cloud": self.alternative_repo.create(problem.id, "Google Cloud", "Сильний набір сервісів для data та сучасних хмарних рішень."),
            "Azure": self.alternative_repo.create(problem.id, "Azure", "Хороша інтеграція з корпоративною екосистемою Microsoft."),
            "DigitalOcean": self.alternative_repo.create(problem.id, "DigitalOcean", "Простий варіант для невеликих команд і стартапів."),
            "Hetzner Cloud": self.alternative_repo.create(problem.id, "Hetzner Cloud", "Вигідний за ціною європейський провайдер."),
        }
        values = {
            "AWS": {"Вартість": 130, "Продуктивність": 9.5, "Масштабованість": 10, "Простота адміністрування": 7.8, "Підтримка": 9.2, "Надійність": 9.8, "Європейські дата-центри": 9.5},
            "Google Cloud": {"Вартість": 120, "Продуктивність": 9.3, "Масштабованість": 9.6, "Простота адміністрування": 8.1, "Підтримка": 8.7, "Надійність": 9.6, "Європейські дата-центри": 9.2},
            "Azure": {"Вартість": 125, "Продуктивність": 9.0, "Масштабованість": 9.5, "Простота адміністрування": 7.6, "Підтримка": 8.9, "Надійність": 9.7, "Європейські дата-центри": 9.4},
            "DigitalOcean": {"Вартість": 70, "Продуктивність": 8.0, "Масштабованість": 7.8, "Простота адміністрування": 9.4, "Підтримка": 7.9, "Надійність": 8.5, "Європейські дата-центри": 8.6},
            "Hetzner Cloud": {"Вартість": 55, "Продуктивність": 8.6, "Масштабованість": 7.9, "Простота адміністрування": 8.7, "Підтримка": 7.5, "Надійність": 8.8, "Європейські дата-центри": 9.0},
        }
        self._insert_values(alternatives, criteria, values)

    def _seed_laptop_problem(self) -> None:
        problem = self.problem_repo.create(
            "Вибір ноутбука для програміста",
            "Порівняння моделей ноутбуків за ціною, продуктивністю, автономністю та мобільністю.",
        )
        criteria = {
            "Ціна": self.criterion_repo.create(problem.id, "Ціна", "minimize", 0.30, "грн"),
            "Продуктивність": self.criterion_repo.create(problem.id, "Продуктивність", "maximize", 0.28, "бал"),
            "Автономність": self.criterion_repo.create(problem.id, "Автономність", "maximize", 0.20, "год"),
            "Вага": self.criterion_repo.create(problem.id, "Вага", "minimize", 0.12, "кг"),
            "Якість дисплея": self.criterion_repo.create(problem.id, "Якість дисплея", "maximize", 0.10, "бал"),
        }
        alternatives = {
            "Lenovo ThinkPad E14": self.alternative_repo.create(problem.id, "Lenovo ThinkPad E14", "Збалансований ноутбук для роботи і навчання."),
            "Apple MacBook Air M2": self.alternative_repo.create(problem.id, "Apple MacBook Air M2", "Дуже автономний та легкий ноутбук."),
            "ASUS VivoBook 15 OLED": self.alternative_repo.create(problem.id, "ASUS VivoBook 15 OLED", "Яскравий дисплей і хороша продуктивність."),
            "Acer Nitro 5": self.alternative_repo.create(problem.id, "Acer Nitro 5", "Потужний ноутбук з акцентом на продуктивність."),
        }
        values = {
            "Lenovo ThinkPad E14": {"Ціна": 38000, "Продуктивність": 8.7, "Автономність": 10, "Вага": 1.41, "Якість дисплея": 8.2},
            "Apple MacBook Air M2": {"Ціна": 52000, "Продуктивність": 9.1, "Автономність": 16, "Вага": 1.24, "Якість дисплея": 9.6},
            "ASUS VivoBook 15 OLED": {"Ціна": 41000, "Продуктивність": 8.9, "Автономність": 9, "Вага": 1.70, "Якість дисплея": 9.4},
            "Acer Nitro 5": {"Ціна": 43000, "Продуктивність": 9.4, "Автономність": 6, "Вага": 2.50, "Якість дисплея": 8.0},
        }
        self._insert_values(alternatives, criteria, values)

    def _seed_framework_problem(self) -> None:
        problem = self.problem_repo.create(
            "Вибір фреймворку для веб-розробки",
            "Порівняння React, Vue та Angular за продуктивністю, складністю входу і популярністю.",
        )
        criteria = {
            "Продуктивність": self.criterion_repo.create(problem.id, "Продуктивність", "maximize", 0.35, "бал"),
            "Простота входу": self.criterion_repo.create(problem.id, "Простота входу", "maximize", 0.25, "бал"),
            "Популярність": self.criterion_repo.create(problem.id, "Популярність", "maximize", 0.25, "бал"),
            "Екосистема": self.criterion_repo.create(problem.id, "Екосистема", "maximize", 0.15, "бал"),
        }
        alternatives = {
            "React": self.alternative_repo.create(problem.id, "React", "Найпопулярніша бібліотека з великою екосистемою."),
            "Vue": self.alternative_repo.create(problem.id, "Vue", "Простий і гнучкий варіант з комфортним входом."),
            "Angular": self.alternative_repo.create(problem.id, "Angular", "Повний фреймворк для великих корпоративних застосунків."),
        }
        values = {
            "React": {"Продуктивність": 9.1, "Простота входу": 8.2, "Популярність": 9.8, "Екосистема": 9.9},
            "Vue": {"Продуктивність": 8.8, "Простота входу": 9.4, "Популярність": 8.7, "Екосистема": 8.6},
            "Angular": {"Продуктивність": 8.9, "Простота входу": 7.2, "Популярність": 8.2, "Екосистема": 9.0},
        }
        self._insert_values(alternatives, criteria, values)

    def _insert_values(self, alternatives, criteria, values) -> None:
        for alt_name, criterion_values in values.items():
            alt = alternatives[alt_name]
            for criterion_name, value in criterion_values.items():
                self.evaluation_repo.upsert(alt.id, criteria[criterion_name].id, float(value))
