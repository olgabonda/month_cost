import sqlite3
import pandas as pd
from pathlib import Path
from app.config import DB_PATH

with sqlite3.connect(DB_PATH) as conn:
    query_1 = """
    SELECT 
        item_name, 
        unit_price_uah
    FROM prices
    WHERE category = ?
    ORDER BY unit_price_uah DESC
    LIMIT ?;
    """
    de_top = pd.read_sql_query(query_1, conn, params=("Groceries", 5))
    
    print("=== Запит 1: Топ-5 найдорожчих товарів у категорії Groceries ===")
    print(de_top)
    print("\n" + "-" * 50 + "\n")

    # Запит 2: Категорії з витратами понад задану суму за період
    query_2 = """
    SELECT 
        c.category,
        COUNT(p.item_name) AS purchases_count,
        SUM(p.quantity * pr.unit_price_uah) AS total_spent_uah
    FROM purchases p
    INNER JOIN categories c ON p.item_name = c.item_name
    INNER JOIN prices pr ON p.item_name = pr.item_name
    WHERE p.date BETWEEN ? AND ?
    GROUP BY c.category
    HAVING SUM(p.quantity * pr.unit_price_uah) > ?
    ORDER BY total_spent_uah DESC;
    """
    de_nov = pd.read_sql_query(
        query_2, 
        conn, 
        params=("2026-11-01", "2026-11-30", 1000)
    )
    
    print("=== Запит 2: Категорії з витратами понад 1000 грн у листопаді ===")
    print(de_nov)