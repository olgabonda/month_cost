from app.models import Purchase
from app.report import (
    format_category_percentages,
    format_category_products,
    format_period_comparison,
)
from app.calculator import (
    calculate_category_percentages,
    calculate_category_products,
    calculate_monthly_category_totals,
    compare_with_previous_period,
)
def _get_previous_month(year: int, month: int) -> tuple[int, int]:
    """Повертає (рік, місяць) для попереднього місяця (враховує перехід через січень)."""
    if month == 1:
        return year - 1, 12
    return year, month - 1

def run_interactive_menu(
    purchases: list[Purchase],
    current_totals: dict[str, float],
    current_year: int,
    current_month: int,
) -> None:
    """Запускає інтерактивне меню аналітики витрат за обраний місяць."""
    while True:
        print("\nОберіть подальшу дію:")
        print("  1 — Вивести відсоткові співвідношення категорій цього місяця")
        print("  2 — Заглибитися в аналітику продуктів конкретної категорії")
        print("  3 — Порівняти категорії з попереднім місяцем")
        print("  Enter — Вийти з програми")

        choice = input("\nВаш вибір: ").strip()

        if not choice:
            break

        if choice == "1":
            percentages = calculate_category_percentages(current_totals)
            print(format_category_percentages(percentages, current_year, current_month))

        elif choice == "2":
            category = input("Введіть назву категорії: ").strip()
            if category not in current_totals:
                print(f"Категорію '{category}' не знайдено у витратах за цей місяць.")
                continue
            products = calculate_category_products(
                purchases, current_year, current_month, category
            )
            print(format_category_products(category, products, current_year, current_month))

        elif choice == "3":
            prev_year, prev_month = _get_previous_month(current_year, current_month)
            previous_totals = calculate_monthly_category_totals(
                purchases, prev_year, prev_month
            )
            comparison = compare_with_previous_period(current_totals, previous_totals)
            print(
                format_period_comparison(
                    comparison,
                    current_period=(current_year, current_month),
                    previous_period=(prev_year, prev_month),
                )
            )

        else:
            print("Невідома команда. Введіть 1, 2, 3 або натисніть Enter.")