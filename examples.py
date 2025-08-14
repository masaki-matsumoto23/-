from datetime import datetime, timezone
from pricing import compute_price, Course, PricingConfig

def demo():
    tz = timezone.utc  # Change this to your local tz if you need timezone-aware times
    # Example: enter 2025-08-14 12:00, leave 2025-08-14 14:35, 3h pack
    start = datetime(2025, 8, 14, 12, 0, 0, tzinfo=tz)
    end = datetime(2025, 8, 14, 14, 35, 0, tzinfo=tz)
    result = compute_price(start, end, Course.PACK_3H)
    print(result.as_dict())

if __name__ == "__main__":
    demo()
