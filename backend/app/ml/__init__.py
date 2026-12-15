import pandas as pd

CATEGORIES = ["shipping_mode", "category_name", "department_name", "market", "order_country",
              "order_region", "customer_segment", "payment_type"]
NUMERIC = ["scheduled_days", "quantity", "product_price", "discount_rate", "order_month",
           "order_day", "order_hour", "order_weekday", "is_weekend"]
FEATURES = NUMERIC + CATEGORIES


def features(records):
    frame = pd.DataFrame(records).copy()
    dates = pd.to_datetime(frame["order_datetime"])
    frame["order_month"] = dates.dt.month
    frame["order_day"] = dates.dt.day
    frame["order_hour"] = dates.dt.hour
    frame["order_weekday"] = dates.dt.day_of_week
    frame["is_weekend"] = (dates.dt.day_of_week >= 5).astype(int)
    return frame[FEATURES]
