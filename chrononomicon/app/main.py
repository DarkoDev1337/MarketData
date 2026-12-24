from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Depends, Form, Request, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import Task, Category, Completion
from app.services.urgency import urgency, importance
from app.services.stats import task_stats
from app.services.formatting import format_interval, split_interval
from app.services.quotes import get_quote




Base.metadata.create_all(bind=engine)

app = FastAPI(title="Chrononomicon", description="Трекер повторяющихся задач")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

# сколько часов в единице, которую выбрал пользователь
UNITS = {"hours": 1, "days": 24, "weeks": 168, "months": 720}

# вариант сортировки
SORTS = {"importance": (lambda r: r["importance"], True), "urgency": (lambda r: r["urgency"], True), "title": (lambda r: r["task"].title.lower(), False),}

def get_task_or_404(db: Session, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Дело не найдено")
    return task


def get_or_create_category(db: Session, name: str):
    name = name.strip()
    if not name:
        return None
    cat = db.scalar(select(Category).where(Category.name == name))
    if cat is None:
        cat = Category(name=name)
        db.add(cat)
    return cat


def to_hours(value: float, unit: str, multiplier: float) -> float:
    hours = value * UNITS.get(unit, 1)
    if hours <= 0 or multiplier <= 0:
        raise HTTPException(status_code=400, detail="Интервал и множитель должны быть больше 0")
    return hours


def render_form(request: Request, db: Session, task: Task | None):
    if task is None:
        form = {"title": "", "description": "", "category": "",
                "interval_value": "1", "interval_unit": "days", "multiplier": "1"}
    else:
        value, unit = split_interval(task.interval_hours)
        form = {"title": task.title, "description": task.description,
                "category": task.category.name if task.category else "",
                "interval_value": f"{value:g}", "interval_unit": unit,
                "multiplier": f"{task.multiplier:g}"}
    return templates.TemplateResponse(request, "task_form.html", {
        "categories": db.scalars(select(Category).order_by(Category.name)).all(),
        "form": form,
        "action": f"/tasks/{task.id}/edit" if task else "/tasks",
        "heading": "Редактирование дела" if task else "Новое дело",
        "button": "Сохранить" if task else "Создать",
    })


@app.get("/")
def index(request: Request, category: str = "", sort: str = "importance", db: Session = Depends(get_db)):
    query = select(Task)
    if category.isdigit():
        query = query.where(Task.category_id == int(category))
    tasks = db.scalars(query).all()

    now = datetime.now()
    rows = [
        {
            "task": t,
            "urgency": urgency(t, now),
            "importance": importance(t, now),
            "interval": format_interval(t.interval_hours),
        }
        for t in tasks
    ]
    key, reverse = SORTS.get(sort, SORTS["importance"])
    rows.sort(key=key, reverse=reverse)

    categories = db.scalars(select(Category).order_by(Category.name)).all()
    return templates.TemplateResponse(
        request, "index.html",
        {"rows": rows, "categories": categories, "selected": category, "sort": sort},
    )


@app.get("/tasks/new")
def new_task_form(request: Request, db: Session = Depends(get_db)):
    return render_form(request, db, None)


@app.post("/tasks")
def create_task(
    title: str = Form(...),
    description: str = Form(""),
    category: str = Form(""),
    interval_value: float = Form(...),
    interval_unit: str = Form(...),
    multiplier: float = Form(1.0),
    db: Session = Depends(get_db),
):
    hours = to_hours(interval_value, interval_unit, multiplier)
    task = Task(
        title=title.strip(),
        description=description.strip(),
        category=get_or_create_category(db, category),
        interval_hours=hours,
        multiplier=multiplier,
    )
    db.add(task)
    db.commit()
    return RedirectResponse("/", status_code=303)

@app.get("/tasks/{task_id}/edit")
def edit_task_form(task_id: int, request: Request, db: Session = Depends(get_db)):
    return render_form(request, db, get_task_or_404(db, task_id))


@app.post("/tasks/{task_id}/edit")
def update_task(
    task_id: int,
    title: str = Form(...),
    description: str = Form(""),
    category: str = Form(""),
    interval_value: float = Form(...),
    interval_unit: str = Form(...),
    multiplier: float = Form(1.0),
    db: Session = Depends(get_db),
):
    task = get_task_or_404(db, task_id)
    task.title = title.strip()
    task.description = description.strip()
    task.category = get_or_create_category(db, category)
    task.interval_hours = to_hours(interval_value, interval_unit, multiplier)
    task.multiplier = multiplier
    db.commit()
    return RedirectResponse(f"/tasks/{task.id}", status_code=303)

@app.get("/tasks/{task_id}")
def task_detail(task_id: int, request: Request, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Дело не найдено")
    history = sorted(task.completions, key=lambda c: c.done_at, reverse=True)
    return templates.TemplateResponse(
        request, "task_detail.html",
        {
            "task": task,
            "urgency": urgency(task),
            "interval": format_interval(task.interval_hours),
            "stats": task_stats(task),
            "history": history,
        },
    )


@app.post("/tasks/{task_id}/delete")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Дело не найдено")
    db.delete(task)
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/tasks/{task_id}/done")
def complete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Дело не найдено")
    now = datetime.now()
    task.last_done_at = now
    db.add(Completion(task=task, done_at=now))
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/quote")
def quote():
    return get_quote()