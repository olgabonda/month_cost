from app.models import CategoryComparison, ProductSummary


def format_warnings(warnings: list[str]) -> str:
    """Форматує список попереджень, які виникли під час читання CSV-файлів."""
    if not warnings:
        return ""

    lines = ["\n[Попередження при завантаженні даних]:"]
    for warning in warnings:
        lines.append(f"  • {warning}")
    return "\n".join(lines)


def format_monthly_summary(
    category_totals: dict[str, float],
    year: int,
    month: int,
) -> str:
    """1. Форматує стартовий звіт: накопичувальні витрати по категоріях за поточний місяць."""
    period = f"{year}-{month:02d}"
    header = f"\n=== Витрати по категоріях за {period} ==="

    if not category_totals:
        return f"{header}\nДані про покупки за цей період відсутні."

    lines = [header]
    for category, amount in category_totals.items():
        lines.append(f"  • {category:<20} {amount:>10.2f} грн")

    grand_total = sum(category_totals.values())
    lines.append("-" * 38)
    lines.append(f"  {'РАЗОМ:':<20} {grand_total:>10.2f} грн")
    return "\n".join(lines)


def format_category_percentages(
    percentages: dict[str, float],
    year: int,
    month: int,
) -> str:
    """2. Форматує відсоткове співвідношення категорій за обраний місяць."""
    period = f"{year}-{month:02d}"
    lines = [f"\n=== Частка категорій у витратах за {period} ==="]

    for category, percent in percentages.items():
        lines.append(f"  • {category:<20} {percent:>6.2f} %")

    return "\n".join(lines)


def format_category_products(
    category: str,
    products: list[ProductSummary],
    year: int,
    month: int,
) -> str:
    """3. Форматує детальну аналітику продуктів усередині конкретної категорії."""
    period = f"{year}-{month:02d}"
    header = f"\n=== Деталізація категорії '{category}' за {period} ==="

    if not products:
        return f"{header}\nУ цій категорії немає покупок за вказаний місяць."

    lines = [header]
    for product in products:
        lines.append(
            f"  • {product.item_name:<20} | "
            f"К-сть: {product.total_quantity:>6.2f} | "
            f"Сума: {product.total_cost:>9.2f} грн ({product.share_percent:>5.1f}%)"
        )

    return "\n".join(lines)


def format_period_comparison(
    comparisons: list[CategoryComparison],
    current_period: tuple[int, int],
    previous_period: tuple[int, int],
) -> str:
    """4. Форматує порівняння витрат по категоріях із попереднім місяцем."""
    curr_str = f"{current_period[0]}-{current_period[1]:02d}"
    prev_str = f"{previous_period[0]}-{previous_period[1]:02d}"
    header = f"\n=== Порівняння витрат: {curr_str} проти {prev_str} ==="

    if not comparisons:
        return f"{header}\nНемає даних для порівняння."

    lines = [header]
    for item in comparisons:
        diff_sign = "+" if item.difference > 0 else ""
        if item.change_percent is not None:
            percent_info = f"{diff_sign}{item.change_percent:.1f}%"
        else:
            percent_info = "нова категорія"

        lines.append(
            f"  • {item.category:<18} | "
            f"Було: {item.previous_amount:>8.2f} | "
            f"Стало: {item.current_amount:>8.2f} | "
            f"Різниця: {diff_sign}{item.difference:>8.2f} грн ({percent_info})"
        )

    return "\n".join(lines)