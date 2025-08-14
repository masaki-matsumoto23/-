from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, time, date
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Dict, Any, List, Tuple, Optional

# ===========================================================
# Manga Café Pricing (Python)
# -----------------------------------------------------------
# - Course is chosen at entry.
# - If the stay exceeds the course duration by > 0 sec,
#   extension fees apply in 10-minute units (ceiling).
# - Night surcharge applies ONLY to extension units that
#   overlap 22:00–05:00. Those units cost +15% (i.e., x1.15).
# - If any second of the unit overlaps the night window,
#   that unit is charged as night.
# - Both tax-exclusive and tax-inclusive totals are returned.
# - Currency amounts are handled with Decimal and HALF_UP rounding.
# ===========================================================

YEN = Decimal  # alias for readability


class Course(Enum):
    NORMAL_1H = "normal_1h"
    PACK_3H = "pack_3h"
    PACK_5H = "pack_5h"
    PACK_8H = "pack_8h"

    @staticmethod
    def duration_and_price_excl(course: "Course") -> Tuple[timedelta, YEN]:
        if course == Course.NORMAL_1H:
            return timedelta(hours=1), YEN("500")
        if course == Course.PACK_3H:
            return timedelta(hours=3), YEN("800")
        if course == Course.PACK_5H:
            return timedelta(hours=5), YEN("1500")
        if course == Course.PACK_8H:
            return timedelta(hours=8), YEN("1900")
        raise ValueError("Unknown course")


@dataclass(frozen=True)
class PricingConfig:
    extension_unit_minutes: int = 10
    extension_unit_fee_excl: YEN = YEN("100")
    night_start: time = time(22, 0, 0)   # 22:00 inclusive
    night_end: time = time(5, 0, 0)      # 05:00 exclusive
    night_surcharge_rate: Decimal = Decimal("0.15")  # +15%
    tax_rate: Decimal = Decimal("0.10")  # 10% consumption tax

    def round_yen(self, value: Decimal) -> YEN:
        # Half-up to the nearest yen
        return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


@dataclass
class Breakdown:
    course: Course
    start: datetime
    end: datetime
    course_duration: timedelta
    base_fee_excl: YEN
    extension_units_total: int
    extension_units_day: int
    extension_units_night: int
    extension_fee_day_excl: YEN
    extension_fee_night_excl: YEN
    subtotal_excl: YEN
    tax_amount: YEN
    total_incl: YEN

    def as_dict(self) -> Dict[str, Any]:
        return {
            "course": self.course.value,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "course_duration_minutes": int(self.course_duration.total_seconds() // 60),
            "base_fee_excl": int(self.base_fee_excl),
            "extension_units_total": self.extension_units_total,
            "extension_units_day": self.extension_units_day,
            "extension_units_night": self.extension_units_night,
            "extension_fee_day_excl": int(self.extension_fee_day_excl),
            "extension_fee_night_excl": int(self.extension_fee_night_excl),
            "subtotal_excl": int(self.subtotal_excl),
            "tax_amount": int(self.tax_amount),
            "total_incl": int(self.total_incl),
        }


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    # Proper interval overlap for [start, end)
    return (a_start < b_end) and (b_start < a_end)


def _generate_night_windows(span_start: datetime, span_end: datetime, night_start: time, night_end: time) -> List[Tuple[datetime, datetime]]:
    """
    Yield all [start, end) night windows that may overlap [span_start, span_end).
    Night window is [D 22:00, (D+1) 05:00) for each date D in the range.
    """
    windows: List[Tuple[datetime, datetime]] = []
    # We'll build windows for dates from (span_start.date() - 1) to (span_end.date() + 1)
    # to safely cover crossings.
    d = span_start.date()
    day_before = (d.toordinal() - 1)
    start_date = span_start.date().fromordinal(day_before)
    end_date = span_end.date()
    # include one extra day after end_date
    extra_end_date = end_date.fromordinal(end_date.toordinal() + 1)

    cur = start_date
    while cur <= extra_end_date:
        night_start_dt = datetime.combine(cur, night_start, tzinfo=span_start.tzinfo)
        # night_end occurs the next day
        next_day = cur.fromordinal(cur.toordinal() + 1)
        night_end_dt = datetime.combine(next_day, night_end, tzinfo=span_start.tzinfo)
        windows.append((night_start_dt, night_end_dt))
        cur = cur.fromordinal(cur.toordinal() + 1)
    return windows


def compute_price(
    start: datetime,
    end: datetime,
    course: Course,
    config: PricingConfig = PricingConfig(),
) -> Breakdown:
    if end <= start:
        raise ValueError("end must be after start")

    course_duration, base_fee_excl = Course.duration_and_price_excl(course)
    covered_until = start + course_duration

    # If exceeded, compute extension
    extension_units_day = 0
    extension_units_night = 0

    if end > covered_until:
        over = end - covered_until
        unit = timedelta(minutes=config.extension_unit_minutes)
        # Ceiling to units
        total_units = _ceil_div(int(over.total_seconds()), int(unit.total_seconds()))
        # Slice into units and classify each one as day or night if it overlaps any night window
        # Pre-generate candidate night windows to avoid per-unit date math
        ext_start = covered_until
        ext_end = covered_until + unit * total_units
        night_windows = _generate_night_windows(ext_start, ext_end, config.night_start, config.night_end)

        cur = ext_start
        for _ in range(total_units):
            chunk_start = cur
            chunk_end = cur + unit
            is_night = any(_overlaps(chunk_start, chunk_end, ns, ne) for (ns, ne) in night_windows)
            if is_night:
                extension_units_night += 1
            else:
                extension_units_day += 1
            cur = chunk_end
    else:
        total_units = 0

    # Fees
    fee_day = config.extension_unit_fee_excl * extension_units_day
    # Night units are +15% (x1.15) per unit
    fee_night = (config.extension_unit_fee_excl * (Decimal("1") + config.night_surcharge_rate)) * extension_units_night

    # Round to yen (they'll already be integral with current numbers, but keep generic)
    fee_day = config.round_yen(fee_day)
    fee_night = config.round_yen(fee_night)

    subtotal_excl = base_fee_excl + fee_day + fee_night
    tax_amount = config.round_yen(subtotal_excl * config.tax_rate)
    total_incl = subtotal_excl + tax_amount

    return Breakdown(
        course=course,
        start=start,
        end=end,
        course_duration=course_duration,
        base_fee_excl=base_fee_excl,
        extension_units_total=extension_units_day + extension_units_night,
        extension_units_day=extension_units_day,
        extension_units_night=extension_units_night,
        extension_fee_day_excl=fee_day,
        extension_fee_night_excl=fee_night,
        subtotal_excl=subtotal_excl,
        tax_amount=tax_amount,
        total_incl=total_incl,
    )
