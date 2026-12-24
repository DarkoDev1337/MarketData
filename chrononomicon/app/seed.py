import random
import sys
from datetime import datetime, timedelta

from sqlalchemy import delete, select

from app.db import Base, SessionLocal, engine
from app.models import Category, Completion, Task

random.seed(42)
DAYS = 120


DEMO = [
    ("Полить цветы", "Дом", 72, 1.0, 0.10, 0),
    ("Помыть полы", "Дом", 168, 1.2, 0.35, 0),
    ("Вынести мусор", "Дом", 48, 1.5, 0.15, 0),
    ("Постирать бельё", "Дом", 120, 1.1, 0.50, 6),
    ("Тренировка", "Здоровье", 48, 1.8, 0.45, 0),
    ("Принять витамины", "Здоровье", 24, 1.3, 0.08, 0),
    ("Созвон с родителями", "Семья", 168, 1.7, 0.25, 9),
    ("Повторить конспекты", "Учёба", 72, 1.6, 0.40, 0),
    ("Бэкап проектов", "Работа", 336, 1.9, 0.30, 0),
    ("Оплатить интернет", "Финансы", 720, 2.0, 0.05, 0),
]


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.scalar(select(Task.id).limit(1)) is not None:
        if "--reset" not in sys.argv:
            print("В базе уже есть дела. Очистить и заполнить заново: python seed.py --reset")
            return
        db.execute(delete(Completion))
        db.execute(delete(Task))
        db.execute(delete(Category))
        db.commit()

    now = datetime.now()
    start = now - timedelta(days=DAYS)
    categories = {}
    total = 0

    for title, cat_name, hours, mult, sigma, idle_days in DEMO:
        category = categories.setdefault(cat_name, Category(name=cat_name))
        task = Task(title=title, description="", category=category,
                    interval_hours=hours, multiplier=mult, created_at=start)
        end = now - timedelta(days=idle_days)

        t, last = start, None
        while True:
            # каждый следующий интервал = план x случайный коэффициент (разброс sigma)
            t += timedelta(hours=hours * random.lognormvariate(0, sigma))
            if t > end:
                break
            task.completions.append(Completion(done_at=t))
            last = t
            total += 1

        task.last_done_at = last
        db.add(task)

    db.commit()
    db.close()
    print(f"Готово: {len(DEMO)} дел, {total} выполнений.")


if __name__ == "__main__":
    main()