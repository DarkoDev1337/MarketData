import statistics

from app.services.urgency import actual_intervals, stability


def task_stats(task) -> dict: #статы
    dates = [c.done_at for c in task.completions]
    intervals = actual_intervals(dates)          # часы между соседними выполнениями

    avg = statistics.mean(intervals) if intervals else None
    deviation = (avg / task.interval_hours * 100 - 100) if avg is not None else None

    if avg is None:
        avg_text = None
    elif avg >= 48:
        avg_text = f"{avg / 24:.1f} дн."
    else:
        avg_text = f"{avg:.1f} ч"

    return {
        "count": len(dates),
        "avg_text": avg_text,
        "deviation": deviation,
        "stability": stability(intervals),
    }