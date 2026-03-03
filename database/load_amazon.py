"""
load_amazon.py

Loads data/amazon.csv into MySQL. Creates two tables:
- products: one row per product with cleaned numeric price/rating fields
- reviews:  one row per review (raw CSV packs multiple reviews per row)

Usage:
    python database/load_amazon.py
"""

import os
import re
from typing import Optional
import pandas as pd
import pymysql
from dotenv import load_dotenv

load_dotenv()

CSV_PATH  = os.path.join(os.path.dirname(__file__), "..", "data", "amazon.csv")
_HOST     = os.getenv("MYSQL_HOST",     "localhost")
_PORT     = int(os.getenv("MYSQL_PORT", "3306"))
_USER     = os.getenv("MYSQL_USER",     "root")
_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
_DATABASE = os.getenv("MYSQL_DATABASE", "ai_data_analyst")


def clean_price(val: str) -> Optional[float]:
    """Convert '1,099' or '399' to float, stripping rupee symbol and commas."""
    if pd.isna(val):
        return None
    cleaned = re.sub(r"[^\d.]", "", str(val))
    try:
        return float(cleaned)
    except ValueError:
        return None


def clean_pct(val: str) -> Optional[float]:
    """Convert '64%' to 64.0."""
    if pd.isna(val):
        return None
    cleaned = re.sub(r"[%\s]", "", str(val))
    try:
        return float(cleaned)
    except ValueError:
        return None


def clean_rating(val: str) -> Optional[float]:
    """Convert '4.2' to float, skip non-numeric values."""
    if pd.isna(val):
        return None
    try:
        return float(str(val).strip())
    except ValueError:
        return None


def clean_rating_count(val: str) -> Optional[int]:
    """Convert '24,269' to 24269."""
    if pd.isna(val):
        return None
    cleaned = re.sub(r"[,\s]", "", str(val))
    try:
        return int(cleaned)
    except ValueError:
        return None


def parse_category(cat: str) -> tuple:
    """
    Split pipe-delimited category string into (main_category, sub_category).
    e.g. 'Computers&Accessories|Cables&Accessories|...' -> ('Computers & Accessories', 'Cables & Accessories')
    """
    parts = [p.strip() for p in str(cat).split("|") if p.strip()]
    main = parts[0].replace("&", " & ") if parts else "Unknown"
    sub  = parts[1].replace("&", " & ") if len(parts) > 1 else main
    return main, sub


def get_connection():
    return pymysql.connect(
        host=_HOST, port=_PORT, user=_USER,
        password=_PASSWORD, database=_DATABASE,
        charset="utf8mb4", autocommit=False,
    )


def ensure_database():
    """Create the database if it doesn't already exist."""
    conn = pymysql.connect(
        host=_HOST, port=_PORT, user=_USER,
        password=_PASSWORD, charset="utf8mb4",
    )
    with conn.cursor() as cur:
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{_DATABASE}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
    conn.close()


def create_tables(conn):
    """Drop and recreate products and reviews tables."""
    with conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        cur.execute("DROP TABLE IF EXISTS reviews;")
        cur.execute("DROP TABLE IF EXISTS products;")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")

        cur.execute("""
            CREATE TABLE products (
                id               INT           NOT NULL AUTO_INCREMENT PRIMARY KEY,
                product_id       VARCHAR(20)   NOT NULL UNIQUE,
                product_name     TEXT          NOT NULL,
                main_category    VARCHAR(100)  NOT NULL,
                sub_category     VARCHAR(100)  NOT NULL,
                discounted_price DECIMAL(10,2),
                actual_price     DECIMAL(10,2),
                discount_pct     DECIMAL(5,2),
                rating           DECIMAL(3,1),
                rating_count     INT,
                about_product    TEXT,
                img_link         TEXT,
                product_link     TEXT,
                INDEX idx_category    (main_category),
                INDEX idx_rating      (rating),
                INDEX idx_discount    (discount_pct),
                INDEX idx_disc_price  (discounted_price)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        cur.execute("""
            CREATE TABLE reviews (
                id             INT          NOT NULL AUTO_INCREMENT PRIMARY KEY,
                product_id     VARCHAR(20)  NOT NULL,
                user_id        VARCHAR(100) NOT NULL,
                user_name      VARCHAR(200),
                review_id      VARCHAR(50)  NOT NULL,
                review_title   TEXT,
                review_content TEXT,
                INDEX idx_rev_product (product_id),
                FOREIGN KEY (product_id) REFERENCES products(product_id)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

    conn.commit()
    print("Tables created.")


def load_data(conn):
    df = pd.read_csv(CSV_PATH, dtype=str)
    print(f"Read {len(df)} rows from amazon.csv")

    # Build product rows
    products_batch = []
    for _, row in df.iterrows():
        main_cat, sub_cat = parse_category(row["category"])
        products_batch.append((
            row["product_id"],
            row["product_name"],
            main_cat,
            sub_cat,
            clean_price(row["discounted_price"]),
            clean_price(row["actual_price"]),
            clean_pct(row["discount_percentage"]),
            clean_rating(row["rating"]),
            clean_rating_count(row["rating_count"]),
            row["about_product"] if pd.notna(row["about_product"]) else None,
            row["img_link"]      if pd.notna(row["img_link"])      else None,
            row["product_link"]  if pd.notna(row["product_link"])  else None,
        ))

    with conn.cursor() as cur:
        cur.executemany(
            """INSERT IGNORE INTO products
               (product_id, product_name, main_category, sub_category,
                discounted_price, actual_price, discount_pct,
                rating, rating_count, about_product, img_link, product_link)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            products_batch,
        )
    conn.commit()
    print(f"Loaded {len(products_batch)} products")

    # Expand reviews (each CSV row has comma-separated lists of users/reviews)
    reviews_batch = []
    for _, row in df.iterrows():
        pid       = row["product_id"]
        uids      = [u.strip() for u in str(row.get("user_id", "")).split(",")      if u.strip()]
        unames    = [n.strip() for n in str(row.get("user_name", "")).split(",")]
        rids      = [r.strip() for r in str(row.get("review_id", "")).split(",")    if r.strip()]
        rtitles   = [t.strip() for t in str(row.get("review_title", "")).split(",")]
        rcontents = [c.strip() for c in str(row.get("review_content", "")).split(",")]

        for i, uid in enumerate(uids):
            reviews_batch.append((
                pid,
                uid,
                unames[i]    if i < len(unames)    else None,
                rids[i]      if i < len(rids)       else None,
                rtitles[i]   if i < len(rtitles)    else None,
                rcontents[i] if i < len(rcontents)  else None,
            ))

    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO reviews
               (product_id, user_id, user_name, review_id, review_title, review_content)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            reviews_batch,
        )
    conn.commit()
    print(f"Loaded {len(reviews_batch)} reviews")


def print_summary(conn):
    print(f"\nDone. Amazon dataset loaded into `{_DATABASE}`\n")
    with conn.cursor() as cur:
        for table in ["products", "reviews"]:
            cur.execute(f"SELECT COUNT(*) FROM `{table}`;")
            count = cur.fetchone()[0]
            print(f"  {table:<15} {count:>6} rows")
    print()


def main():
    print(f"Connecting to MySQL at {_HOST}:{_PORT} / {_DATABASE} ...")
    ensure_database()
    conn = get_connection()
    try:
        create_tables(conn)
        load_data(conn)
        print_summary(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
