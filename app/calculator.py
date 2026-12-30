from operator import itemgetter
from app.models import CategoryComparison, ProductSummary, Purchase
from datetime import date

def _get_base_item_name(item_name: str) -> str:
    """Відкидає суфікс дубліката: 'Кава (2)' -> 'Кава'."""
    if item_name.endswith(")") and " (" in item_name:
        base_part, suffix = item_name.rsplit(" (", 1)
        if suffix[:-1].isdigit():
            return base_part
    return item_name


def calculate_monthly_category_totals(
    purchases: list[Purchase],
    year: int,
    month: int,
) -> dict[str, float]:
    """1. Рахує суму витрат по категоріях за обраний рік і місяць (від більшої до меншої)."""
    totals: dict[str, float] = {}

    for purchase in purchases:
        if purchase.purchase_date.year != year or purchase.purchase_date.month != month:
            continue
        totals[purchase.category] = totals.get(purchase.category, 0.0) + purchase.total_cost

    sorted_totals = sorted(totals.items(), key=itemgetter(1), reverse=True)
    return {category: round(amount, 2) for category, amount in sorted_totals}


def calculate_category_percentages(
    category_totals: dict[str, float],
) -> dict[str, float]:
    """2. Рахує відсоткову частку кожної категорії від загальних витрат за місяць."""
    grand_total = sum(category_totals.values())
    if grand_total <= 0:
        return {category: 0.0 for category in category_totals}

    return {
        category: round((amount / grand_total) * 100, 2)
        for category, amount in category_totals.items()
    }


def calculate_category_products(
    purchases: list[Purchase],
    year: int,
    month: int,
    category: str,
) -> list[ProductSummary]:
    """3. Повертає список продуктів обраної категорії за місяць із сумою, кількістю та часткою."""
    costs: dict[str, float] = {}
    quantities: dict[str, float] = {}

    for purchase in purchases:
        is_target_period = (
            purchase.purchase_date.year == year and purchase.purchase_date.month == month
        )
        if not is_target_period or purchase.category != category:
            continue

        name = _get_base_item_name(purchase.item_name)
        costs[name] = costs.get(name, 0.0) + purchase.total_cost
        quantities[name] = quantities.get(name, 0.0) + purchase.quantity

    category_total = sum(costs.values())
    sorted_products = sorted(costs.items(), key=itemgetter(1), reverse=True)

    result: list[ProductSummary] = []
    for name, total_cost in sorted_products:
        share = (total_cost / category_total * 100) if category_total > 0 else 0.0
        result.append(
            ProductSummary(
                item_name=name,
                total_cost=round(total_cost, 2),
                total_quantity=round(quantities[name], 3),
                share_percent=round(share, 2),
            )
        )

    return result


def compare_with_previous_period(
    current_totals: dict[str, float],
    previous_totals: dict[str, float],
) -> list[CategoryComparison]:
    """4. Порівнює витрати по категоріях поточного місяця з попереднім."""
    all_categories = sorted(set(current_totals) | set(previous_totals))
    comparisons: list[CategoryComparison] = []

    for category in all_categories:
        current_amount = current_totals.get(category, 0.0)
        previous_amount = previous_totals.get(category, 0.0)
        difference = round(current_amount - previous_amount, 2)

        change_percent: float | None = None
        if previous_amount > 0:
            change_percent = round((difference / previous_amount) * 100, 2)

        comparisons.append(
            CategoryComparison(
                category=category,
                previous_amount=round(previous_amount, 2),
                current_amount=round(current_amount, 2),
                difference=difference,
                change_percent=change_percent,
            )
        )

    return comparisons

def get_period_options(purchases: list[Purchase]) -> tuple[list[int], date]:
    """Повертає відсортований список доступних років та найсвіжішу дату покупки."""
    years = sorted({p.purchase_date.year for p in purchases} | {date.today().year}, reverse=True)
    latest_date = max((p.purchase_date for p in purchases), default=date.today())
    return years, latest_date

def calculate_all_months_totals(purchases: list[Purchase]) -> dict[str, float]:
    """Рахує загальну суму витрат за кожен місяць у хронологічному порядку."""
    totals: dict[str, float] = {}
    for purchase in purchases:
        period = f"{purchase.purchase_date.year}-{purchase.purchase_date.month:02d}"
        totals[period] = totals.get(period, 0.0) + purchase.total_cost

    return {period: round(totals[period], 2) for period in sorted(totals)}