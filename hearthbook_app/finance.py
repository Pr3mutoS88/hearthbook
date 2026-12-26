"""Reine Rechenfunktionen ohne Oberfläche (Sparziel-Prognose, Fälligkeiten) – gut testbar."""
import math
import re
from datetime import datetime


def goal_forecast(target, saved, monthly_rate, due_iso, today):
    """Pure savings-goal forecast (kept outside the UI so it can be unit-tested).

    Returns a dict with: left, done, months_needed, reach_month (YYYY-MM),
    months_left (until due month), needed_rate, late.
    Contributions are assumed at the start of each following month.
    """
    left = max(0.0, float(target) - float(saved))
    result = dict(left=left, done=left <= 0.004, months_needed=None, reach_month=None,
                  months_left=None, needed_rate=None, late=False)
    if result["done"]:
        return result
    current_index = today.year * 12 + today.month - 1
    if monthly_rate and monthly_rate > 0:
        months = math.ceil(left / monthly_rate - 1e-9)
        index = current_index + months
        result["months_needed"] = months
        result["reach_month"] = f"{index // 12:04d}-{index % 12 + 1:02d}"
    if due_iso:
        due = datetime.strptime(due_iso, "%Y-%m-%d").date()
        months_left = (due.year * 12 + due.month - 1) - current_index
        result["months_left"] = months_left
        result["needed_rate"] = left / months_left if months_left > 0 else None
        if result["reach_month"] is not None:
            result["late"] = result["reach_month"] > due.strftime("%Y-%m")
        elif months_left <= 0:
            result["late"] = True
    return result


def due_months(frequency, first_month):
    """Calendar months (1–12) in which a quarterly/yearly fixed cost is paid."""
    if not first_month:
        return []
    if frequency == "Jährlich":
        return [first_month]
    if frequency == "Quartalsweise":
        return sorted(((first_month - 1 + 3 * k) % 12) + 1 for k in range(4))
    return list(range(1, 13))


def due_day_number(value):
    match = re.match(r"\s*(\d{1,2})", str(value or ""))
    return min(31, max(1, int(match.group(1)))) if match else 1
