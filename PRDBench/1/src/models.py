"""Data models for the Restaurant Supply Chain Analysis System."""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Dish:
    """Represents a dish in the system."""
    dish_id: int
    name: str
    category: str
    price: float
    cooking_time: int

    def to_dict(self) -> dict:
        return {
            "dish_id": self.dish_id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "cooking_time": self.cooking_time,
        }

    def __str__(self) -> str:
        return f"Dish(id={self.dish_id}, name='{self.name}', category='{self.category}', price={self.price}, cooking_time={self.cooking_time})"


@dataclass
class Ingredient:
    """Represents an ingredient entry for a dish."""
    dish_id: int
    ingredient_name: str
    quantity: float
    unit: str
    cost_per_unit: float
    allergen: str = ""

    @property
    def total_cost(self) -> float:
        """Calculate the total cost of this ingredient."""
        return self.quantity * self.cost_per_unit

    def to_dict(self) -> dict:
        return {
            "dish_id": self.dish_id,
            "ingredient_name": self.ingredient_name,
            "quantity": self.quantity,
            "unit": self.unit,
            "cost_per_unit": self.cost_per_unit,
            "allergen": self.allergen,
        }


@dataclass
class Order:
    """Represents a sales order."""
    order_id: int
    dish_id: int
    quantity: int
    sale_time: datetime
    settlement_price: float

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "dish_id": self.dish_id,
            "quantity": self.quantity,
            "sale_time": self.sale_time.strftime("%Y-%m-%d %H:%M:%S"),
            "settlement_price": self.settlement_price,
        }


@dataclass
class SimilarityGroup:
    """Represents a group of similar dishes."""
    canonical_name: str
    members: list = field(default_factory=list)
    total_orders: int = 0
    avg_price: float = 0.0
    fluctuation_coefficient: float = 0.0
