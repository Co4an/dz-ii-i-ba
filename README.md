# ДЗ ИИ и БА — Анализ опозданий доставки Olist

Учебный проект по анализу данных и бизнес-аналитике на публичном датасете
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
Цель — исследовать, **почему заказы доставляются с опозданием** относительно
обещанной даты, и построить дашборд в Yandex DataLens.

## Содержимое

| Файл | Описание |
|------|----------|
| [`olist_delivery_analysis.ipynb`](olist_delivery_analysis.ipynb) | Основной ноутбук: EDA, фичи, анализ факторов опоздания, модель |
| [`build_datalens_dataset.py`](build_datalens_dataset.py) | Сборка плоского CSV для дашборда в Yandex DataLens (join 8 таблиц, целевая `is_late`, метрики времени, координаты продавцов) |

## Целевая метрика

Заказ считается **опоздавшим** (`is_late = 1`), если фактическая дата доставки
покупателю позже обещанной (`order_delivered_customer_date > order_estimated_delivery_date`).
Анализ ведётся только по доставленным заказам (`order_status == "delivered"`).

## Данные

CSV-файлы **не включены** в репозиторий (см. `.gitignore`). Чтобы воспроизвести:

1. Скачайте датасет с Kaggle и распакуйте в папку `data/`:
   ```
   data/
   ├── olist_orders_dataset.csv
   ├── olist_order_items_dataset.csv
   ├── olist_order_payments_dataset.csv
   ├── olist_order_reviews_dataset.csv
   ├── olist_products_dataset.csv
   ├── olist_customers_dataset.csv
   ├── olist_sellers_dataset.csv
   ├── olist_geolocation_dataset.csv
   └── product_category_name_translation.csv
   ```
2. Установите зависимости: `pip install pandas numpy jupyter scikit-learn`
3. Соберите датасет для дашборда: `python3 build_datalens_dataset.py`
4. Откройте ноутбук: `jupyter notebook olist_delivery_analysis.ipynb`

## Стек

Python · pandas · numpy · scikit-learn · Jupyter · Yandex DataLens
