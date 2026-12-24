def format_interval(hours: float) -> str:
    if hours >= 168 and hours % 168 == 0:
        return f"{hours / 168:g} нед."
    if hours >= 24 and hours % 24 == 0:
        return f"{hours / 24:g} дн."
    return f"{hours:g} ч"

def split_interval(hours: float) -> tuple[float, str]:
    #Обратное действи
    if hours >= 720 and hours % 720 == 0:
        return hours / 720, "months"
    if hours >= 168 and hours % 168 == 0:
        return hours / 168, "weeks"
    if hours >= 24 and hours % 24 == 0:
        return hours / 24, "days"
    return hours, "hours"