import streamlit as st
import pandas as pd

from datetime import date
from app.config import PRICES_FILE, PURCHASES_FILE
from app.data_loader import load_prices, load_purchases, add_purchase
from app.exceptions import DataFileError
from app.calculator import (calculate_monthly_category_totals,
                           calculate_category_percentages,
                           calculate_category_products,
                           compare_with_previous_period,
                           get_period_options,
                           calculate_all_months_totals,
                           )

# Заголовок
st.set_page_config(page_title="My budget", layout="wide")
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 1rem;
        }
        [data-testid="stSidebarHeader"] {
            padding-top: 1rem;
            padding-bottom: 0.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title ("My expenses")
st.write ("Recording and analysis of monthly expenses by category and individual items")

# Завантаження даних
@st.cache_data
def data():
    prices, price_warnings = load_prices(PRICES_FILE)
    purchases, purchase_warnings = load_purchases(PURCHASES_FILE, prices)
    return prices, purchases, price_warnings + purchase_warnings

try: prices, purchases, warnings = data()
except DataFileError as error:
    st.error(str(error))
    st.stop()

if warnings:
    with st.expander(f"Incorrect input data. Data warnings({len(warnings)})"):
        for w in warnings:
            st.caption(w)


# Панель місяць, рік
st.sidebar.header("Period")
years, latest_date = get_period_options(purchases)
year = st.sidebar.selectbox("Year",years, index=years.index(latest_date.year))
month = st.sidebar.selectbox("Month", list(range(1, 13)), index=latest_date.month - 1) 

# Панель для вводу нових витрат
st.sidebar.divider()
st.sidebar.header("Add Expense")

# Вивід повідомлення про успіх після st.rerun()
if "form_success" in st.session_state:
    st.sidebar.success(st.session_state.pop("form_success"))

with st.sidebar.form("add_form", clear_on_submit=True):
    # Можна вибрати товар зі списку або вписати назву нового вручну
    item_name = st.selectbox("Product", sorted(prices.keys()), accept_new_options=True)
    quantity = st.number_input("Quantity", min_value=0.1, value=1.0, step=0.5)
    purchase_date = st.date_input("Date", value=date.today())

    # Схований блок: відкривається тільки коли вписано новий товар, якого ще немає в прайсі
    with st.expander("New product details \n (if not in list)"):
        categories = sorted({p.category for p in prices.values()})
        new_category = st.selectbox("Category", categories, accept_new_options=True)
        new_price = st.number_input("Price per unit (UAH)", min_value=0.0, value=0.0, step=1.0)

    if st.form_submit_button("Save", use_container_width=True) and item_name:
        if item_name.strip() not in prices and new_price == 0:
            st.error("Please enter the price for the new product.")
        else:
            add_purchase(
                PURCHASES_FILE,
                PRICES_FILE,
                prices,
                purchases,
                purchase_date,
                item_name,
                quantity,
                new_category,
                new_price,
            )
            st.session_state["form_success"] = f"Expense '{item_name.strip()}' saved!"
            st.cache_data.clear()
            st.rerun()


# Вивід інформації за поточний місяць
total_month = calculate_monthly_category_totals(purchases, year, month)
sum_month = sum(total_month.values())

if not total_month:
    st.metric(f"Expenses for {year}-{month:02d}", f"{sum_month:.2f}")
    st.info("No expenses recorded for this period yet. Add your first expense in the sidebar!")
    st.stop()
shares = calculate_category_percentages (total_month)
col_total, col_shares = st.columns([1, 2])
with col_total:
    st.metric(f"Total for {year}-{month:02d}", f"{sum_month:,.2f}")
with col_shares:
    shares_df = pd.DataFrame([
        {"Category": cat, "Amount": total_month[cat], "Share (%)": pct}
        for cat, pct in shares.items()
    ])
    st.dataframe(shares_df,
                  use_container_width=True,
                    hide_index=True,
                    column_config={
            "Amount": st.column_config.NumberColumn(format="%,.2f"),
            "Share (%)": st.column_config.NumberColumn(format="%.2f%%"),
        },
                    )

#  Графіки та інтерактивне меню продуктів
st.divider()
st.subheader("Products in Category")

col_cat, col_prod = st.columns(2)
selected_category = col_cat.selectbox(
    "Select category",
    list(total_month.keys()),
    format_func=lambda cat: f"{cat} — {shares[cat]:.1f}% ({total_month[cat]:,.2f})",
)

products = calculate_category_products(purchases, year, month, selected_category)
products_df = pd.DataFrame(products)

product_shares = {p.item_name: p.share_percent for p in products}
selected_product = col_prod.selectbox(
    "Filter by product",
    ["All"] + list(products_df["item_name"]),
    format_func=lambda item: "All products (100%)" if item == "All" else f"{item} ({product_shares[item]:.1f}%)",
)

if selected_product != "All":
    products_df = products_df[products_df["item_name"] == selected_product]

st.dataframe(
    products_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "total_cost": st.column_config.NumberColumn("Total Cost", format="%,.2f"),
        "share_percent": st.column_config.NumberColumn("Share (%)", format="%.2f%%"),
    },
)

# Розміщення графіків
st.divider()
col_bar, col_line = st.columns(2)

with col_bar:
    st.subheader(f"Expenses by Category \n ({year}-{month:02d})")
    st.bar_chart(pd.Series(total_month), color="#086756")

with col_line:
    st.subheader("Monthly Spending Trend")
    monthly_trend = calculate_all_months_totals(purchases)
    st.line_chart(pd.Series(monthly_trend), color="#042B5B")