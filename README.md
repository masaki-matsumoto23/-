# Manga Café Pricing (Python)

Python implementation of a manga café pricing logic with:
- Fixed course at entry (1h / 3h / 5h / 8h)
- 10-minute extension units (ceiling)
- Night surcharge (+15%) for extension units overlapping **22:00–05:00**
- Returns tax-exclusive and tax-inclusive totals

## Requirements
- Python 3.9+

## Install
No external deps. Clone or copy the folder.

## Usage

```bash
python examples.py
```

Or use it as a library:

```python
from datetime import datetime, timezone
from pricing import compute_price, Course

start = datetime(2025, 8, 14, 12, 0, 0, tzinfo=timezone.utc)
end   = datetime(2025, 8, 14, 14, 35, 0, tzinfo=timezone.utc)

result = compute_price(start, end, Course.PACK_3H)

print(result.as_dict())
# => {
#   'course': 'pack_3h',
#   'start': '2025-08-14T12:00:00+00:00',
#   'end': '2025-08-14T14:35:00+00:00',
#   'course_duration_minutes': 180,
#   'base_fee_excl': 800,
#   'extension_units_total': 1,
#   'extension_units_day': 1,
#   'extension_units_night': 0,
#   'extension_fee_day_excl': 100,
#   'extension_fee_night_excl': 0,
#   'subtotal_excl': 900,
#   'tax_amount': 90,
#   'total_incl': 990
# }
```

> Note on timezones: you may pass naive or timezone-aware datetimes. If you use timezone-aware datetimes, keep `start.tzinfo` and `end.tzinfo` consistent.

## Business Rules Implemented
- Course fee covers the exact course duration from entry.
- If the customer stays longer than the course time by even **1 second**, extensions apply.
- Extension billing uses **ceil** to the next 10 minutes.
- For **each** 10-minute extension unit, if **any** second overlaps 22:00–05:00, that unit is charged as night (+15%).
- Tax is computed with **Decimal** and HALF_UP rounding (you can change the rate via `PricingConfig`).

## Tests

```bash
python tests.py
```

## Configuration
You can customize settings with `PricingConfig`:
- `extension_unit_minutes` (default 10)
- `extension_unit_fee_excl` (default 100)
- `night_start` (default 22:00)
- `night_end` (default 05:00)
- `night_surcharge_rate` (default 0.15)
- `tax_rate` (default 0.10)
