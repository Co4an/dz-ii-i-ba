"""
Готовит плоский CSV для загрузки в Yandex DataLens.
Повторяет join-логику ноутбука, но оставляет только поля, нужные дашборду,
и добавляет человекочитаемые столбцы (даты, метки, названия дней).
Запуск: python3 build_datalens_dataset.py
"""
import pandas as pd
import numpy as np
import os

DATA = "./data/"
out = "datalens_dataset.csv"

# ── Загрузка ──────────────────────────────────────────────────────────────
orders   = pd.read_csv(DATA + "olist_orders_dataset.csv")
items    = pd.read_csv(DATA + "olist_order_items_dataset.csv")
payments = pd.read_csv(DATA + "olist_order_payments_dataset.csv")
sellers  = pd.read_csv(DATA + "olist_sellers_dataset.csv")
customers= pd.read_csv(DATA + "olist_customers_dataset.csv")
products = pd.read_csv(DATA + "olist_products_dataset.csv")
reviews  = pd.read_csv(DATA + "olist_order_reviews_dataset.csv")
geo      = pd.read_csv(DATA + "olist_geolocation_dataset.csv")
try:
    trans = pd.read_csv(DATA + "product_category_name_translation.csv")
except FileNotFoundError:
    trans = None

# ── Только доставленные заказы ────────────────────────────────────────────
orders = orders[orders["order_status"] == "delivered"].copy()
for c in ["order_purchase_timestamp", "order_delivered_customer_date",
          "order_estimated_delivery_date"]:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")
orders = orders.dropna(subset=["order_delivered_customer_date",
                               "order_estimated_delivery_date",
                               "order_purchase_timestamp"])

# ── Целевая переменная и метрики времени ──────────────────────────────────
orders["delay_days"] = (
    orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]
).dt.total_seconds() / 86400
orders["is_late"] = (orders["delay_days"] > 0).astype(int)
orders["is_late_label"] = np.where(orders["is_late"] == 1, "Опоздание", "Вовремя")

orders["delivery_days"] = (
    orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
).dt.total_seconds() / 86400
orders["estimated_days"] = (
    orders["order_estimated_delivery_date"] - orders["order_purchase_timestamp"]
).dt.total_seconds() / 86400

ts = orders["order_purchase_timestamp"]
orders["purchase_date"] = ts.dt.date
orders["year_month"]    = ts.dt.to_period("M").astype(str)   # '2017-05'
orders["purchase_year"] = ts.dt.year
orders["purchase_hour"] = ts.dt.hour
dow_ru = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
orders["purchase_weekday"] = ts.dt.dayofweek.map(lambda i: dow_ru[i])
orders["purchase_dow_num"] = ts.dt.dayofweek

# ── Агрегация позиций заказа ──────────────────────────────────────────────
items_agg = items.groupby("order_id", as_index=False).agg(
    item_count=("order_item_id", "max"),
    price=("price", "sum"),
    freight_value=("freight_value", "sum"),
    product_id=("product_id", "first"),
    seller_id=("seller_id", "first"),
)
df = orders.merge(items_agg, on="order_id", how="left")
df["freight_ratio"] = df["freight_value"] / (df["price"] + 1)

# ── Платежи ───────────────────────────────────────────────────────────────
pay_agg = payments.groupby("order_id", as_index=False).agg(
    payment_value=("payment_value", "sum"),
    payment_installments=("payment_installments", "max"),
    payment_type=("payment_type", "first"),
)
df = df.merge(pay_agg, on="order_id", how="left")

# ── Продавцы ──────────────────────────────────────────────────────────────
df = df.merge(sellers, on="seller_id", how="left")

# ── Покупатели ────────────────────────────────────────────────────────────
df = df.merge(customers, on="customer_id", how="left")

# ── Товары (+ перевод категории на английский) ────────────────────────────
df = df.merge(products, on="product_id", how="left")
if trans is not None:
    df = df.merge(trans, on="product_category_name", how="left")
    df["product_category"] = df["product_category_name_english"].fillna(
        df["product_category_name"]).fillna("unknown")
else:
    df["product_category"] = df["product_category_name"].fillna("unknown")
df["product_volume_cm3"] = (
    df["product_length_cm"] * df["product_height_cm"] * df["product_width_cm"])

# ── Отзывы ────────────────────────────────────────────────────────────────
rev = reviews.groupby("order_id", as_index=False).agg(
    review_score=("review_score", "mean"))
df = df.merge(rev, on="order_id", how="left")

# ── Координаты продавца (средние по zip) — для карты ──────────────────────
geo_avg = geo.groupby("geolocation_zip_code_prefix", as_index=False).agg(
    seller_lat=("geolocation_lat", "mean"),
    seller_lng=("geolocation_lng", "mean"))
geo_avg = geo_avg.rename(columns={"geolocation_zip_code_prefix": "seller_zip_code_prefix"})
df = df.merge(geo_avg, on="seller_zip_code_prefix", how="left")

# ── Итоговый набор колонок для дашборда ───────────────────────────────────
cols = [
    "order_id", "purchase_date", "year_month", "purchase_year",
    "purchase_hour", "purchase_weekday", "purchase_dow_num",
    "is_late", "is_late_label", "delay_days", "delivery_days", "estimated_days",
    "seller_id", "seller_state", "seller_city",
    "customer_state", "customer_city",
    "product_category", "product_weight_g", "product_volume_cm3",
    "price", "freight_value", "freight_ratio",
    "payment_value", "payment_installments", "payment_type",
    "item_count", "review_score",
    "seller_lat", "seller_lng",
]
out_df = df[cols].copy()

# Округление для компактности
for c in ["delay_days", "delivery_days", "estimated_days", "freight_ratio",
          "price", "freight_value", "payment_value", "seller_lat", "seller_lng"]:
    out_df[c] = out_df[c].round(2)

out_df.to_csv(out, index=False, encoding="utf-8-sig")  # BOM → корректная кириллица в DataLens

print(f"✅ {out}: {out_df.shape[0]:,} строк × {out_df.shape[1]} столбцов")
print(f"   Размер: {os.path.getsize(out) // 1024} KB")
print(f"   Доля опозданий: {out_df['is_late'].mean()*100:.1f}%")
print(f"   Период: {out_df['year_month'].min()} — {out_df['year_month'].max()}")
print("\nКолонки:")
for c in cols:
    print(f"   - {c}")
