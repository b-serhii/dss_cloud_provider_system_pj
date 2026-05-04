from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from app.db import Base, engine, get_db
from app.models import Alternative, Criterion, Evaluation, Problem, Rule
from app.services import (
    apply_votes_from_csv,
    get_or_create_demo_problem,
    get_problem_state,
    import_csv_text,
    import_from_google_sheet,
    upsert_evaluation,
)

app = FastAPI(title="DSS Cloud | СППР")
Base.metadata.create_all(bind=engine)


def ensure_sqlite_schema():
    with engine.connect() as conn:
        existing = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(criteria)")}
        if "threshold" not in existing:
            conn.exec_driver_sql("ALTER TABLE criteria ADD COLUMN threshold FLOAT")
        if "threshold_operator" not in existing:
            conn.exec_driver_sql("ALTER TABLE criteria ADD COLUMN threshold_operator VARCHAR DEFAULT ''")
        conn.commit()


ensure_sqlite_schema()
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


def redirect_home(problem_id=None, msg=None):
    url = "/"
    params = []
    if problem_id:
        params.append(f"problem_id={problem_id}")
    if msg:
        params.append(f"msg={msg}")
    if params:
        url += "?" + "&".join(params)
    return RedirectResponse(url, status_code=303)


@app.get("/")
def index(request: Request, problem_id: int | None = None, msg: str | None = None):
    if not problem_id:
        problem_id = get_or_create_demo_problem()
    state = get_problem_state(problem_id)
    state["msg"] = msg
    return templates.TemplateResponse(request, "index.html", state)


@app.post("/problem")
def create_problem(name: str = Form(...), description: str = Form("")):
    db = get_db()
    try:
        p = Problem(name=name.strip(), description=description.strip())
        db.add(p)
        db.commit(); db.refresh(p)
        return redirect_home(p.id, "Задачу створено")
    finally:
        db.close()


@app.post("/alternative")
def add_alternative(problem_id: int = Form(...), name: str = Form(...)):
    db = get_db()
    try:
        if name.strip():
            db.add(Alternative(problem_id=problem_id, name=name.strip()))
            db.commit()
        return redirect_home(problem_id, "Альтернативу додано")
    finally:
        db.close()


@app.post("/criterion")
def add_criterion(problem_id: int = Form(...), name: str = Form(...), weight: float = Form(1), type: str = Form("maximize")):
    db = get_db()
    try:
        if name.strip():
            db.add(Criterion(problem_id=problem_id, name=name.strip(), weight=weight, type=type))
            db.commit()
        return redirect_home(problem_id, "Критерій додано")
    finally:
        db.close()


@app.post("/matrix/save")
async def save_matrix(request: Request):
    form = await request.form()
    problem_id = int(form.get("problem_id"))
    db = get_db()
    try:
        for key, value in form.items():
            if key.startswith("eval_"):
                _, alt_id, crit_id = key.split("_")
                upsert_evaluation(db, int(alt_id), int(crit_id), float(str(value).replace(",", ".") or 0))
            elif key.startswith("weight_"):
                crit_id = int(key.split("_")[1])
                c = db.query(Criterion).filter_by(id=crit_id, problem_id=problem_id).first()
                if c:
                    c.weight = float(str(value).replace(",", ".") or 0)
            elif key.startswith("type_"):
                crit_id = int(key.split("_")[1])
                c = db.query(Criterion).filter_by(id=crit_id, problem_id=problem_id).first()
                if c:
                    c.type = value
            elif key.startswith("threshold_"):
                crit_id = int(key.split("_")[1])
                c = db.query(Criterion).filter_by(id=crit_id, problem_id=problem_id).first()
                if c:
                    c.threshold = float(str(value).replace(",", ".")) if str(value).strip() else None
            elif key.startswith("thop_"):
                crit_id = int(key.split("_")[1])
                c = db.query(Criterion).filter_by(id=crit_id, problem_id=problem_id).first()
                if c:
                    c.threshold_operator = value
        db.commit()
        return redirect_home(problem_id, "Матрицю, ваги та пороги збережено")
    finally:
        db.close()


@app.post("/import/csv")
async def import_csv(problem_id: int = Form(...), agreement_method: str = Form("mean"), file: UploadFile = File(...)):
    text = (await file.read()).decode("utf-8-sig")
    msg = import_csv_text(problem_id, text, agreement_method)
    return redirect_home(problem_id, msg)


@app.post("/import/google")
def import_google(problem_id: int = Form(...), url: str = Form(...), agreement_method: str = Form("mean")):
    msg = import_from_google_sheet(problem_id, url, agreement_method)
    return redirect_home(problem_id, msg)


@app.post("/votes/csv")
async def votes_csv(problem_id: int = Form(...), vote_method: str = Form("borda"), file: UploadFile = File(...)):
    text = (await file.read()).decode("utf-8-sig")
    msg = apply_votes_from_csv(problem_id, text, vote_method)
    return redirect_home(problem_id, msg)


@app.post("/rule")
def add_rule(problem_id: int = Form(...), criterion_id: int = Form(...), operator: str = Form(...), value: float = Form(...), action: str = Form("reject"), percent: float = Form(20)):
    db = get_db()
    try:
        db.add(Rule(problem_id=problem_id, criterion_id=criterion_id, operator=operator, value=value, action=action, percent=percent, is_active=True))
        db.commit()
        return redirect_home(problem_id, "Правило додано")
    finally:
        db.close()


@app.post("/delete/{kind}/{item_id}")
def delete_item(kind: str, item_id: int, problem_id: int = Form(...)):
    db = get_db()
    try:
        model = {"alternative": Alternative, "criterion": Criterion, "rule": Rule}.get(kind)
        if model:
            item = db.query(model).filter_by(id=item_id).first()
            if item:
                db.delete(item)
                db.commit()
        return redirect_home(problem_id, "Елемент видалено")
    finally:
        db.close()
