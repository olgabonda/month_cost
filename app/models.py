from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class PriceItem:
    item_name: str
    category: str
    unit_price: float


@dataclass(frozen=True)
class Purchase:
    purchase_date: date
    item_name: str
    category: str
    quantity: float
    unit: str
    unit_price: float

    @property
    def total_cost(self) -> float:
        return self.quantity * self.unit_price


@dataclass(frozen=True)
class ProductSummary:
    item_name: str
    total_cost: float
    total_quantity: float
    share_percent: float


@dataclass(frozen=True)
class CategoryComparison:
    category: str
    previous_amount: float
    current_amount: float
    difference: float
    change_percent: float | None