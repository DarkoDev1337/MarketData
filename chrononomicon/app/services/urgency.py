from datetime import datetime
import statistics


def urgency(task, now=None) -> float:
    #Срочность в процентах
    now = now or datetime.now()
    start = task.last_done_at or task.created_at
    hours = (now - start).total_seconds() / 3600
    return hours / task.interval_hours * 100


def importance(task, now=None) -> float:
    #Важность = срочность x множитель
    return urgency(task, now) * task.multiplier


def actual_intervals(done_dates) -> list[float]:
    #Фактические интервалы между выполнениями в часах
    d = sorted(done_dates)
    return [(b - a).total_seconds() / 3600 for a, b in zip(d, d[1:])]


def stability(intervals: list[float]) -> float | None:
    #max(0, 1 - sigma / среднее) x 100
    if len(intervals) < 3:
        return None
    mean = statistics.mean(intervals)
    sigma = statistics.pstdev(intervals)
    return max(0, 1 - sigma / mean) * 100