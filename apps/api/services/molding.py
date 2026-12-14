"""Screen measurements against the frozen drawing without authorizing release."""
import csv
from decimal import Decimal
from io import StringIO
from math import isfinite


def trace_summary(raw):
    if not raw:
        return None
    reader = csv.reader(StringIO(raw.lstrip("\ufeff")), strict=True)
    header = next(reader, [])
    if (not 2 <= len(header) <= 100 or header[0] != "time_s"
            or len(set(header)) != len(header) or any(not h.strip() for h in header)):
        raise ValueError("Expected time_s and unique sensor columns")
    previous = -1
    count = 0
    for row in reader:
        values = list(map(float, row))
        if (len(row) != len(header) or not all(map(isfinite, values))
                or values[0] < 0 or values[0] <= previous):
            raise ValueError("Check numeric signals and increasing time_s")
        previous = values[0]
        count += 1
    if not count:
        raise ValueError("Missing samples")
    return {"channels": header[1:], "rows": count}


def assess(cycle, readings):
    target = Decimal(str(cycle["thickness_mm"]))
    tolerance = Decimal(str(cycle["tolerance_mm"]))
    limits = {
        "thickness_mm": (target - tolerance, target + tolerance),
        "s1_pv_um": (0, Decimal(str(cycle["s1_limit_um"]))),
        "s2_pv_um": (0, Decimal(str(cycle["s2_limit_um"]))),
    }
    outcomes = {key: set() for key in limits}
    for reading in readings:
        metric = reading["metric"]
        low, high = limits[metric]
        outcomes[metric].add(low <= Decimal(str(reading["value"])) <= high)
    if any(len(values) > 1 for values in outcomes.values()):
        return "review"
    if any(False in values for values in outcomes.values()):
        return "outside"
    return "within" if all(outcomes.values()) else "pending"
