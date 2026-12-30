import csv
from pathlib import Path
from app.exceptions import DataFileError
from app.models import PriceItem, Purchase
from datetime import date, datetime


def _read_csv(file_path: Path, required_columns: set[str]) -> list[tuple[int, dict[str, str]]]:
    """Перевіряє файл, заголовки та повертає список (номер_рядка, очищений_словник)."""
    try:
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            missing_columns = required_columns - set(reader.fieldnames or ())
            if missing_columns:
                raise DataFileError(
                    f"У {file_path.name} відсутні колонки: {missing_columns}")
            cleaned_rows = []
            for row_index, row in enumerate(reader, start=2):
                cleaned_row = {}
                for column_name, cell_value in row.items():
                    if column_name is not None:
                        cleaned_row[column_name] = (cell_value or "").strip()
                cleaned_rows.append((row_index, cleaned_row))
            return cleaned_rows

    except FileNotFoundError as error:
        raise DataFileError(f"Файл не знайдено: {file_path}") from error
    except UnicodeDecodeError as error:
        raise DataFileError(f"Помилка кодування у {file_path.name}. Використовуйте UTF-8.") from error

def _parse_float(raw_value: str) -> float | None:
    """Перетворює рядок на скінченне число >= 0 або повертає None при помилці."""
    try:
        parsed_value = float(raw_value.replace(",", "."))
        if 0 <= parsed_value < float("inf"):
            return parsed_value
        return None
    except (ValueError, AttributeError):
        return None


def load_prices(file_path: Path) -> tuple[dict[str, PriceItem], list[str]]:
    """Завантажує довідник цін із CSV-файлу, нумеруючи дублікати товарів."""
    required_columns = {"item_name", "category", "unit_price_uah"}
    rows = _read_csv(file_path, required_columns)

    prices: dict[str, PriceItem] = {}
    warnings: list[str] = []

    for line_number, row in rows:
        item_name = row["item_name"]
        category = row["category"]
        raw_unit_price = row["unit_price_uah"]

        if not item_name or not category or not raw_unit_price:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Порожня клітинка. Рядок пропущено."
            )
            continue

        unit_price = _parse_float(raw_unit_price)
        if unit_price is None:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Некоректна ціна '{raw_unit_price}'. Рядок пропущено."
            )
            continue

        original_name = item_name
        duplicate_number = 2
        while item_name in prices:
            item_name = f"{original_name} ({duplicate_number})"
            duplicate_number += 1

        if item_name != original_name:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Дублікат товару '{original_name}' збережено як '{item_name}'."
            )

        prices[item_name] = PriceItem(
            item_name=item_name,
            category=category,
            unit_price=unit_price,
        )

    if not prices:
        raise DataFileError("Довідник цін порожній або не містить коректних рядків.")

    return prices, warnings


def load_purchases(
    file_path: Path, prices: dict[str, PriceItem]
) -> tuple[list[Purchase], list[str]]:
    """Завантажує список покупок із CSV-файлу, звіряючи товари та категорії з довідником цін."""
    required_columns = {"date", "item_name", "category", "quantity", "unit"}
    rows = _read_csv(file_path, required_columns)

    purchases: list[Purchase] = []
    warnings: list[str] = []

    for line_number, row in rows:
        raw_date = row["date"]
        item_name = row["item_name"]
        raw_category = row["category"]
        raw_quantity = row["quantity"]
        unit = row["unit"]

        if not raw_date or not item_name or not raw_quantity:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Порожня обов'язкова клітинка (дата, товар або кількість). Рядок пропущено."
            )
            continue

        try:
            parsed_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Невірний формат дати '{raw_date}' (потрібно РРРР-ММ-ДД)."
            )
            continue

        quantity = _parse_float(raw_quantity)
        if quantity is None or quantity <= 0:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Кількість '{raw_quantity}' має бути числом > 0."
            )
            continue

        if item_name not in prices:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Товар '{item_name}' відсутній у довіднику цін."
            )
            continue

        price_item = prices[item_name]
        if not raw_category:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Порожня категорія для '{item_name}'. Взято '{price_item.category}'."
            )
        elif raw_category != price_item.category:
            warnings.append(
                f"[{file_path.name}, рядок {line_number}] Категорію '{raw_category}' для '{item_name}' виправлено на '{price_item.category}'."
            )

        purchases.append(
            Purchase(
                purchase_date=parsed_date,
                item_name=item_name,
                category=price_item.category,
                quantity=quantity,
                unit=unit or "unit",
                unit_price=price_item.unit_price,
            )
        )

    if not purchases:
        raise DataFileError(
            f"Файл '{file_path.name}' порожній або не містить коректних записів про покупки."
        )

    return purchases, warnings


def _append_csv_row(file_path: Path, row: list[object]) -> None:
    """Безпечно дописує рядок у CSV, гарантуючи перехід на новий рядок у кінці файлу."""
    needs_newline = False
    if file_path.exists() and file_path.stat().st_size > 0:
        with file_path.open("rb") as f:
            f.seek(-1, 2)
            needs_newline = f.read(1) != b"\n"

    with file_path.open("a", encoding="utf-8", newline="") as f:
        if needs_newline:
            f.write("\n")
        csv.writer(f).writerow(row)


def add_purchase(
    purchases_file: Path,
    prices_file: Path,
    prices: dict[str, PriceItem],
    purchases: list[Purchase],
    purchase_date: date,
    item_name: str,
    quantity: float,
    new_category: str = "Other",
    new_price: float = 0.0,
) -> None:
    """Зберігає нову покупку (і додає товар у довідник цін, якщо його там ще немає)."""
    clean_name = item_name.strip()

    if clean_name not in prices:
        category = (new_category or "Other").strip()
        _append_csv_row(prices_file, [clean_name, category, round(new_price, 2)])
    else:
        category = prices[clean_name].category

    unit = next((p.unit for p in purchases if p.item_name == clean_name), "pcs")
    _append_csv_row(
        purchases_file,
        [purchase_date.strftime("%Y-%m-%d"), clean_name, category, quantity, unit],
    )