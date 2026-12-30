from pathlib import Path
import pytest

from app.calculator import (
    calculate_category_percentages,
    calculate_category_products,
    calculate_monthly_category_totals,
    compare_with_previous_period,
)
from app.data_loader import load_prices, load_purchases
from app.exceptions import DataFileError
from app.models import PriceItem


@pytest.fixture
def sample_prices(tmp_path: Path) -> dict[str, PriceItem]:
    """Створює тестовий довідник цін і повертає завантажений словник."""
    prices_file = tmp_path / "prices.csv"
    prices_file.write_text(
        "item_name,category,unit_price_uah\n"
        "Dairy,Groceries,40.0\n"
        "Shampoo,Hygiene,100.0\n",
        encoding="utf-8",
    )
    prices, _ = load_prices(prices_file)
    return prices


def _create_purchases_file(tmp_path: Path, rows_text: str) -> Path:
    """Допоміжна функція для швидкого створення CSV-файлу покупок."""
    file_path = tmp_path / "purchases.csv"
    header = "date,item_name,category,quantity,unit\n"
    file_path.write_text(header + rows_text, encoding="utf-8")
    return file_path


def test_wrong_category_takes_price_category_and_warns(
    tmp_path: Path, sample_prices: dict[str, PriceItem]
):
    purchases_file = _create_purchases_file(
        tmp_path,
        "2026-10-02,Dairy,Hygiene,2.0,pcs\n",
    )

    purchases, warnings = load_purchases(purchases_file, sample_prices)

    assert len(purchases) == 1
    assert purchases[0].category == sample_prices["Dairy"].category
    assert purchases[0].total_cost == round(
        purchases[0].quantity * sample_prices["Dairy"].unit_price, 2
    )
    assert len(warnings) == 1


def test_invalid_rows_are_skipped_with_warnings(
    tmp_path: Path, sample_prices: dict[str, PriceItem]
):
    invalid_rows = [
        "2026-10-02,UnknownItem,Groceries,1.0,pcs",
        "2026-10-03,,Groceries,2.0,pcs",
        ",Dairy,Groceries,1.0,pcs",
        "2026-10-05,Dairy,Groceries,0,pcs",
        "2026-10-06,Dairy,Groceries,-3,pcs",
    ]
    valid_row = "2026-10-07,Shampoo,Hygiene,1.0,pcs"

    purchases_file = _create_purchases_file(
        tmp_path, "\n".join(invalid_rows + [valid_row]) + "\n"
    )

    purchases, warnings = load_purchases(purchases_file, sample_prices)

    assert len(purchases) == 1
    assert len(warnings) == len(invalid_rows)


def test_all_invalid_purchases_raises_error(
    tmp_path: Path, sample_prices: dict[str, PriceItem]
):
    purchases_file = _create_purchases_file(
        tmp_path,
        "2026-10-02,UnknownItem,Groceries,1.0,pcs\n",
    )

    with pytest.raises(DataFileError):
        load_purchases(purchases_file, sample_prices)


def test_monthly_calculations_invariants(
    tmp_path: Path, sample_prices: dict[str, PriceItem]
):
    purchases_file = _create_purchases_file(
        tmp_path,
        "2026-10-15,Dairy,Groceries,2.0,pcs\n"
        "2026-11-10,Dairy,Groceries,3.0,pcs\n"
        "2026-11-20,Shampoo,Hygiene,1.0,pcs\n",
    )
    purchases, _ = load_purchases(purchases_file, sample_prices)

    target_year, target_month = 2026, 11
    prev_year, prev_month = 2026, 10

    # 1. Інваріант сум: сума по категоріях має дорівнювати сумі всіх покупок за цей місяць
    nov_totals = calculate_monthly_category_totals(purchases, target_year, target_month)
    expected_nov_sum = round(
        sum(
            p.total_cost
            for p in purchases
            if p.purchase_date.year == target_year and p.purchase_date.month == target_month
        ),
        2,
    )
    assert round(sum(nov_totals.values()), 2) == expected_nov_sum
    # Перевірка сортування за спаданням
    assert list(nov_totals.values()) == sorted(nov_totals.values(), reverse=True)

    # 2. Інваріант відсотків: сума часток усіх категорій має дорівнювати 100%
    percentages = calculate_category_percentages(nov_totals)
    assert pytest.approx(sum(percentages.values()), abs=0.05) == 100.0

    # 3. Інваріант деталізації: сума продуктів категорії дорівнює загальній сумі цієї категорії
    target_category = "Groceries"
    products = calculate_category_products(
        purchases, target_year, target_month, target_category
    )
    assert round(sum(item.total_cost for item in products), 2) == nov_totals[target_category]
    assert pytest.approx(sum(item.share_percent for item in products), abs=0.05) == 100.0

    # 4. Інваріант порівняння періодів: різниця завжди дорівнює (поточне - попереднє)
    oct_totals = calculate_monthly_category_totals(purchases, prev_year, prev_month)
    comparisons = compare_with_previous_period(nov_totals, oct_totals)

    assert len(comparisons) == len(set(nov_totals) | set(oct_totals))
    for comp in comparisons:
        assert comp.difference == round(comp.current_amount - comp.previous_amount, 2)