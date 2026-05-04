import csv
import io
import math
import statistics
from collections import defaultdict
from urllib.parse import urlparse, parse_qs
from urllib.request import urlopen

from app.db import get_db
from app.models import Alternative, Criterion, Evaluation, ExpertScore, Problem, Rule, Vote


def close(db):
    try:
        db.close()
    except Exception:
        pass


def normalize_weights(criteria):
    total = sum(max(c.weight or 0, 0) for c in criteria)
    if total <= 0:
        return {c.id: 1 / len(criteria) for c in criteria} if criteria else {}
    return {c.id: max(c.weight or 0, 0) / total for c in criteria}


def get_or_create_demo_problem():
    db = get_db()
    try:
        problem = db.query(Problem).first()
        if problem:
            return problem.id
        problem = Problem(name="Вибір хмарного провайдера", description="Демонстраційна задача СППР")
        db.add(problem)
        db.commit()
        db.refresh(problem)
        alternatives = ["AWS", "Azure", "Google Cloud"]
        criteria = [
            ("Ціна", 0.30, "minimize"),
            ("Продуктивність", 0.35, "maximize"),
            ("Надійність", 0.20, "maximize"),
            ("Підтримка", 0.15, "maximize"),
        ]
        alt_map = {}
        crit_map = {}
        for name in alternatives:
            alt = Alternative(name=name, problem_id=problem.id)
            db.add(alt)
            db.flush()
            alt_map[name] = alt
        for name, weight, ctype in criteria:
            c = Criterion(name=name, weight=weight, type=ctype, problem_id=problem.id)
            db.add(c)
            db.flush()
            crit_map[name] = c
        values = {
            "AWS": {"Ціна": 8, "Продуктивність": 9, "Надійність": 9, "Підтримка": 8},
            "Azure": {"Ціна": 7, "Продуктивність": 8, "Надійність": 8, "Підтримка": 9},
            "Google Cloud": {"Ціна": 6, "Продуктивність": 9, "Надійність": 8, "Підтримка": 7},
        }
        for alt_name, row in values.items():
            for crit_name, value in row.items():
                db.add(Evaluation(value=value, alternative_id=alt_map[alt_name].id, criterion_id=crit_map[crit_name].id))
        db.commit()
        return problem.id
    finally:
        close(db)


def get_problem_state(problem_id=None):
    db = get_db()
    try:
        problems = db.query(Problem).order_by(Problem.id).all()
        if not problems:
            close(db)
            pid = get_or_create_demo_problem()
            return get_problem_state(pid)
        problem = db.query(Problem).filter_by(id=problem_id).first() if problem_id else problems[0]
        if not problem:
            problem = problems[0]
        alts = db.query(Alternative).filter_by(problem_id=problem.id).order_by(Alternative.id).all()
        crits = db.query(Criterion).filter_by(problem_id=problem.id).order_by(Criterion.id).all()
        rules = db.query(Rule).filter_by(problem_id=problem.id).order_by(Rule.id.desc()).all()
        votes = db.query(Vote).filter_by(problem_id=problem.id).all()
        experts_count = db.query(ExpertScore).filter_by(problem_id=problem.id).count()
        matrix, _ = get_matrix(problem.id)
        results = all_results(problem.id)
        explanation = explain(problem.id, results.get("additive", []))
        sensitivity = sensitivity_analysis(problem.id)
        scenarios = scenario_analysis(problem.id)
        return {
            "problems": problems,
            "problem": problem,
            "alts": alts,
            "crits": crits,
            "matrix": matrix,
            "rules": rules,
            "votes_count": len(votes),
            "experts_count": experts_count,
            "results": results,
            "explanation": explanation,
            "sensitivity": sensitivity,
            "scenarios": scenarios,
        }
    finally:
        close(db)


def compare(a, op, b):
    if op == ">": return a > b
    if op == "<": return a < b
    if op == ">=": return a >= b
    if op == "<=": return a <= b
    if op in ("=", "=="): return abs(a - b) < 1e-9
    return False


def normalize(value, values, criterion_type):
    values = [float(v) for v in values if v is not None]
    if not values:
        return 0
    if criterion_type == "minimize":
        max_v, min_v = max(values), min(values)
        if max_v == min_v:
            return 1
        return (max_v - value) / (max_v - min_v)
    max_v, min_v = max(values), min(values)
    if max_v == min_v:
        return 1
    return (value - min_v) / (max_v - min_v)


def get_matrix(problem_id):
    db = get_db()
    try:
        alts = db.query(Alternative).filter_by(problem_id=problem_id).order_by(Alternative.id).all()
        crits = db.query(Criterion).filter_by(problem_id=problem_id).order_by(Criterion.id).all()
        matrix = []
        for alt in alts:
            row = {"id": alt.id, "name": alt.name, "values": [], "raw": {}}
            for c in crits:
                e = db.query(Evaluation).filter_by(alternative_id=alt.id, criterion_id=c.id).first()
                value = float(e.value) if e else 0.0
                row["values"].append(value)
                row["raw"][c.id] = value
            matrix.append(row)
        return matrix, crits
    finally:
        close(db)


def threshold_allowed(alt_row, criteria):
    failed = []
    for c in criteria:
        if c.threshold is not None and c.threshold_operator:
            v = alt_row["raw"].get(c.id, 0)
            if not compare(v, c.threshold_operator, c.threshold):
                failed.append(f"{c.name}: {v} не відповідає {c.threshold_operator} {c.threshold}")
    return failed


def apply_rules_to_score(problem_id, alt_row, criteria, base_score):
    db = get_db()
    applied, rejected, score = [], False, base_score
    try:
        rules = db.query(Rule).filter_by(problem_id=problem_id, is_active=True).all()
        for rule in rules:
            value = alt_row["raw"].get(rule.criterion_id, 0)
            criterion = next((c for c in criteria if c.id == rule.criterion_id), None)
            if criterion and compare(value, rule.operator, rule.value):
                if rule.action == "reject":
                    rejected = True
                    applied.append(f"IF {criterion.name} {rule.operator} {rule.value} THEN відхилити")
                elif rule.action == "penalty":
                    score *= max(0, 1 - (rule.percent or 0) / 100)
                    applied.append(f"IF {criterion.name} {rule.operator} {rule.value} THEN штраф -{rule.percent}%")
                elif rule.action == "bonus":
                    score *= 1 + (rule.percent or 0) / 100
                    applied.append(f"IF {criterion.name} {rule.operator} {rule.value} THEN бонус +{rule.percent}%")
        return score, rejected, applied
    finally:
        close(db)


def calculate(problem_id, method="additive"):
    db = get_db()
    try:
        alts = db.query(Alternative).filter_by(problem_id=problem_id).order_by(Alternative.id).all()
        criteria = db.query(Criterion).filter_by(problem_id=problem_id).order_by(Criterion.id).all()
        if not alts or not criteria:
            return []
        weights = normalize_weights(criteria)
        matrix, _ = get_matrix(problem_id)
        by_criterion_values = defaultdict(list)
        for row in matrix:
            for c in criteria:
                by_criterion_values[c.id].append(row["raw"].get(c.id, 0))
        results = []
        for row in matrix:
            failed = threshold_allowed(row, criteria)
            parts = []
            for c in criteria:
                raw = row["raw"].get(c.id, 0)
                norm = normalize(raw, by_criterion_values[c.id], c.type)
                parts.append((c, norm, weights.get(c.id, 0)))
            if method == "cautious":
                base = min(norm for _, norm, _ in parts) if parts else 0
            elif method == "multiplicative":
                base = 1
                for _, norm, w in parts:
                    base *= max(norm, 0.0001) ** w
            else:
                base = sum(norm * w for _, norm, w in parts)
            score, rejected_by_rule, applied = apply_rules_to_score(problem_id, row, criteria, base)
            allowed = not failed and not rejected_by_rule
            results.append({
                "name": row["name"],
                "score": round(score if allowed else 0, 4),
                "allowed": allowed,
                "failed": failed,
                "applied_rules": applied,
                "details": [{"criterion": c.name, "normalized": round(n, 3), "weight": round(w, 3), "impact": round(n*w, 3)} for c, n, w in parts],
            })
        return sorted(results, key=lambda x: (x["allowed"], x["score"]), reverse=True)
    finally:
        close(db)


def topsis(problem_id):
    db = get_db()
    try:
        criteria = db.query(Criterion).filter_by(problem_id=problem_id).order_by(Criterion.id).all()
        matrix, _ = get_matrix(problem_id)
        if not criteria or not matrix:
            return []
        weights = normalize_weights(criteria)
        norm = {row["name"]: {} for row in matrix}
        for c in criteria:
            denom = math.sqrt(sum(row["raw"].get(c.id, 0) ** 2 for row in matrix)) or 1
            for row in matrix:
                norm[row["name"]][c.id] = (row["raw"].get(c.id, 0) / denom) * weights.get(c.id, 0)
        ideal_pos, ideal_neg = {}, {}
        for c in criteria:
            vals = [norm[row["name"]][c.id] for row in matrix]
            if c.type == "minimize":
                ideal_pos[c.id], ideal_neg[c.id] = min(vals), max(vals)
            else:
                ideal_pos[c.id], ideal_neg[c.id] = max(vals), min(vals)
        results = []
        for row in matrix:
            d_pos = math.sqrt(sum((norm[row["name"]][c.id] - ideal_pos[c.id]) ** 2 for c in criteria))
            d_neg = math.sqrt(sum((norm[row["name"]][c.id] - ideal_neg[c.id]) ** 2 for c in criteria))
            score = d_neg / (d_pos + d_neg) if (d_pos + d_neg) else 0
            failed = threshold_allowed(row, criteria)
            score, rejected, applied = apply_rules_to_score(problem_id, row, criteria, score)
            allowed = not failed and not rejected
            results.append({"name": row["name"], "score": round(score if allowed else 0, 4), "allowed": allowed, "failed": failed, "applied_rules": applied, "details": []})
        return sorted(results, key=lambda x: (x["allowed"], x["score"]), reverse=True)
    finally:
        close(db)


def all_results(problem_id):
    return {
        "additive": calculate(problem_id, "additive"),
        "cautious": calculate(problem_id, "cautious"),
        "multiplicative": calculate(problem_id, "multiplicative"),
        "topsis": topsis(problem_id),
    }


def explain(problem_id, ranking):
    if not ranking:
        return "Додайте альтернативи, критерії та оцінки, щоб отримати пояснення."
    best = next((r for r in ranking if r.get("allowed")), ranking[0])
    if not best.get("allowed"):
        return "Усі альтернативи були відхилені порогами або правилами. Змініть обмеження чи оцінки."
    impacts = sorted(best.get("details", []), key=lambda x: x["impact"], reverse=True)
    lead = f"Найкраща альтернатива — {best['name']} з інтегральною оцінкою {best['score']}."
    if impacts:
        top = ", ".join(f"{i['criterion']} ({i['impact']})" for i in impacts[:3])
        lead += f" Найбільше на результат вплинули критерії: {top}."
    if best.get("applied_rules"):
        lead += " Застосовані правила: " + "; ".join(best["applied_rules"]) + "."
    return lead


def sensitivity_analysis(problem_id):
    db = get_db()
    try:
        criteria = db.query(Criterion).filter_by(problem_id=problem_id).order_by(Criterion.id).all()
        base = calculate(problem_id, "additive")
        base_best = base[0]["name"] if base else "—"
        rows = []
        for c in criteria:
            original = c.weight
            c.weight = original * 1.2
            db.commit()
            changed = calculate(problem_id, "additive")
            c.weight = original
            db.commit()
            rows.append({"criterion": c.name, "change": "+20%", "best": changed[0]["name"] if changed else "—", "stable": (changed[0]["name"] if changed else "—") == base_best})
        return {"base_best": base_best, "rows": rows}
    finally:
        close(db)


def scenario_analysis(problem_id):
    db = get_db()
    try:
        criteria = db.query(Criterion).filter_by(problem_id=problem_id).order_by(Criterion.id).all()
        if not criteria:
            return []
        original = {c.id: c.weight for c in criteria}
        scenarios = []
        definitions = [
            ("Базовий", {}),
            ("Акцент на мінімізацію", {c.id: c.weight * 1.4 for c in criteria if c.type == "minimize"}),
            ("Акцент на максимізацію", {c.id: c.weight * 1.4 for c in criteria if c.type == "maximize"}),
        ]
        for name, changes in definitions:
            for c in criteria:
                c.weight = changes.get(c.id, original[c.id])
            db.commit()
            res = calculate(problem_id, "additive")
            scenarios.append({"name": name, "best": res[0]["name"] if res else "—", "score": res[0]["score"] if res else 0})
        for c in criteria:
            c.weight = original[c.id]
        db.commit()
        return scenarios
    finally:
        close(db)


def upsert_evaluation(db, alt_id, crit_id, value):
    ev = db.query(Evaluation).filter_by(alternative_id=alt_id, criterion_id=crit_id).first()
    if not ev:
        ev = Evaluation(alternative_id=alt_id, criterion_id=crit_id, value=float(value))
        db.add(ev)
    else:
        ev.value = float(value)


def import_csv_text(problem_id, text, agreement_method="mean"):
    db = get_db()
    try:
        reader = csv.DictReader(io.StringIO(text.strip()))
        required = {"alternative", "criterion", "value"}
        if not reader.fieldnames or not required.issubset({h.strip().lower() for h in reader.fieldnames}):
            return "CSV має містити колонки: alternative, criterion, value. Опційно: expert."
        normalized_fields = {h.strip().lower(): h for h in reader.fieldnames}
        grouped = defaultdict(list)
        count = 0
        for row in reader:
            alt_name = row[normalized_fields["alternative"]].strip()
            crit_name = row[normalized_fields["criterion"]].strip()
            value = float(str(row[normalized_fields["value"]]).replace(",", "."))
            expert = row.get(normalized_fields.get("expert", ""), "Експерт") if normalized_fields.get("expert") else "Експерт"
            grouped[(alt_name, crit_name)].append(value)
            db.add(ExpertScore(problem_id=problem_id, expert=expert, alternative_name=alt_name, criterion_name=crit_name, value=value))
            count += 1
        for (alt_name, crit_name), values in grouped.items():
            alt = db.query(Alternative).filter_by(problem_id=problem_id, name=alt_name).first()
            if not alt:
                alt = Alternative(problem_id=problem_id, name=alt_name)
                db.add(alt); db.flush()
            crit = db.query(Criterion).filter_by(problem_id=problem_id, name=crit_name).first()
            if not crit:
                crit = Criterion(problem_id=problem_id, name=crit_name, weight=1.0, type="maximize")
                db.add(crit); db.flush()
            if agreement_method == "median":
                agreed = statistics.median(values)
            elif agreement_method == "geometric":
                positive = [max(v, 0.0001) for v in values]
                agreed = math.prod(positive) ** (1 / len(positive))
            else:
                agreed = sum(values) / len(values)
            upsert_evaluation(db, alt.id, crit.id, agreed)
        db.commit()
        return f"Імпортовано {count} експертних оцінок. Метод узгодження: {agreement_method}."
    except Exception as exc:
        db.rollback()
        return f"Помилка імпорту: {exc}"
    finally:
        close(db)


def google_sheet_to_csv_url(url):
    if "docs.google.com/spreadsheets" not in url:
        return url
    parsed = urlparse(url)
    gid = parse_qs(parsed.fragment).get("gid", ["0"])[0] if parsed.fragment else parse_qs(parsed.query).get("gid", ["0"])[0]
    base = url.split("/edit")[0]
    return f"{base}/export?format=csv&gid={gid}"


def import_from_google_sheet(problem_id, url, agreement_method="mean"):
    try:
        csv_url = google_sheet_to_csv_url(url.strip())
        with urlopen(csv_url, timeout=15) as response:
            text = response.read().decode("utf-8-sig")
        return import_csv_text(problem_id, text, agreement_method)
    except Exception as exc:
        return f"Не вдалося імпортувати Google Таблицю. Перевірте, чи вона опублікована/доступна за посиланням. Деталі: {exc}"


def apply_votes_from_csv(problem_id, text, method="borda"):
    db = get_db()
    try:
        reader = csv.DictReader(io.StringIO(text.strip()))
        if not reader.fieldnames or "criterion" not in [h.strip().lower() for h in reader.fieldnames]:
            return "CSV для голосування має містити criterion і одну з колонок: rank, points, approved."
        fields = {h.strip().lower(): h for h in reader.fieldnames}
        db.query(Vote).filter_by(problem_id=problem_id).delete()
        data = defaultdict(list)
        for row in reader:
            crit = row[fields["criterion"]].strip()
            rank = float(row.get(fields.get("rank", ""), 1) or 1)
            points = float(row.get(fields.get("points", ""), 0) or 0)
            approved_raw = str(row.get(fields.get("approved", ""), "")).lower()
            approved = approved_raw in ("1", "true", "yes", "так", "+")
            voter = row.get(fields.get("voter", ""), "Голос") if fields.get("voter") else "Голос"
            db.add(Vote(problem_id=problem_id, voter=voter, criterion_name=crit, rank=rank, points=points, approved=approved))
            data[crit].append({"rank": rank, "points": points, "approved": approved})
        scores = {}
        n = max(len(data), 1)
        for crit, votes in data.items():
            if method == "plurality":
                scores[crit] = sum(1 for v in votes if v["rank"] == 1)
            elif method == "approval":
                scores[crit] = sum(1 for v in votes if v["approved"])
            elif method == "points":
                scores[crit] = sum(v["points"] for v in votes)
            else:  # borda
                scores[crit] = sum(max(n - v["rank"] + 1, 0) for v in votes)
        total = sum(scores.values()) or 1
        for crit_name, score in scores.items():
            c = db.query(Criterion).filter_by(problem_id=problem_id, name=crit_name).first()
            if not c:
                c = Criterion(problem_id=problem_id, name=crit_name, type="maximize")
                db.add(c)
            c.weight = score / total
        db.commit()
        return f"Голоси імпортовано. Ваги критеріїв оновлено методом: {method}."
    except Exception as exc:
        db.rollback()
        return f"Помилка голосування: {exc}"
    finally:
        close(db)
