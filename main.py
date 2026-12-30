import sys
from datetime import date
from pathlib import Path

from app.interact import run_interactive_menu
from app.data_loader import load_prices, load_purchases
from app.exceptions import BudgetError
from app.report import format_monthly_summary, format_warnings
from app.calculator import calculate_monthly_category_totals
from app.config import DATA_DIR

def main() -> None:
    
    data_dir = DATA_DIR
    today = date.today()

    try:
        prices, price_warnings = load_prices(data_dir / "prices.csv")
        purchases, purchase_warnings = load_purchases(data_dir / "purchases.csv", prices)

        all_warnings = price_warnings + purchase_warnings
        if all_warnings:
            print(format_warnings(all_warnings))

        if len(sys.argv) > 2 and sys.argv[1].isdigit() and sys.argv[2].isdigit():
            current_year, current_month = int(sys.argv[1]), int(sys.argv[2])
        else:
            current_totals = calculate_monthly_category_totals(
                purchases, today.year, today.month
            )
            if current_totals:
                current_year, current_month = today.year, today.month
            else:
                latest_date = max(purchase.purchase_date for purchase in purchases)
                current_year, current_month = latest_date.year, latest_date.month
      
        current_totals = calculate_monthly_category_totals(
            purchases, current_year, current_month
        )
        print(format_monthly_summary(current_totals, current_year, current_month))

        if current_totals:
            run_interactive_menu(purchases, current_totals, current_year, current_month)

    except (BudgetError, ValueError) as error:
        print(f"\n[Помилка програми]: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()