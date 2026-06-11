"""Utility functions for CSV I/O and data file management."""

import csv
import os
from typing import List

from .models import Dish, Ingredient, Order
from datetime import datetime


# Paths relative to the project root (PRDBench/1/)
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

DISHES_FILE = os.path.join(DATA_DIR, "dishes.csv")
INGREDIENTS_FILE = os.path.join(DATA_DIR, "ingredients.csv")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.csv")
APPROXIMATE_DISHES_FILE = os.path.join(DATA_DIR, "approximate_dishes.csv")


def ensure_data_dir():
    """Ensure the data directory exists."""
    os.makedirs(DATA_DIR, exist_ok=True)


def load_dishes(filepath: str = None) -> List[Dish]:
    """Load dishes from a CSV file."""
    if filepath is None:
        filepath = DISHES_FILE
    dishes = []
    if not os.path.exists(filepath):
        return dishes
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                dish = Dish(
                    dish_id=int(row.get("dish_id", 0)),
                    name=row.get("name", ""),
                    category=row.get("category", ""),
                    price=float(row.get("price", 0)),
                    cooking_time=int(row.get("cooking_time", 0)),
                )
                dishes.append(dish)
            except (ValueError, KeyError):
                continue
    return dishes


def save_dishes(dishes: List[Dish], filepath: str = None):
    """Save dishes to a CSV file."""
    if filepath is None:
        filepath = DISHES_FILE
    ensure_data_dir()
    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["dish_id", "name", "category", "price", "cooking_time"])
        writer.writeheader()
        for dish in dishes:
            writer.writerow(dish.to_dict())


def load_ingredients(filepath: str = None) -> List[Ingredient]:
    """Load ingredients from a CSV file."""
    if filepath is None:
        filepath = INGREDIENTS_FILE
    ingredients = []
    if not os.path.exists(filepath):
        return ingredients
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                ingredient = Ingredient(
                    dish_id=int(row.get("dish_id", 0)),
                    ingredient_name=row.get("ingredient_name", ""),
                    quantity=float(row.get("quantity", 0)),
                    unit=row.get("unit", ""),
                    cost_per_unit=float(row.get("cost_per_unit", 0)),
                    allergen=row.get("allergen", "").strip(),
                )
                ingredients.append(ingredient)
            except (ValueError, KeyError):
                continue
    return ingredients


def save_ingredients(ingredients: List[Ingredient], filepath: str = None):
    """Save ingredients to a CSV file."""
    if filepath is None:
        filepath = INGREDIENTS_FILE
    ensure_data_dir()
    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["dish_id", "ingredient_name", "quantity", "unit", "cost_per_unit", "allergen"])
        writer.writeheader()
        for ing in ingredients:
            writer.writerow(ing.to_dict())


def load_orders(filepath: str = None) -> List[Order]:
    """Load orders from a CSV file."""
    if filepath is None:
        filepath = ORDERS_FILE
    orders = []
    if not os.path.exists(filepath):
        return orders
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                order = Order(
                    order_id=int(row.get("order_id", 0)),
                    dish_id=int(row.get("dish_id", 0)),
                    quantity=int(row.get("quantity", 0)),
                    sale_time=datetime.strptime(row.get("sale_time", ""), "%Y-%m-%d %H:%M:%S"),
                    settlement_price=float(row.get("settlement_price", 0)),
                )
                orders.append(order)
            except (ValueError, KeyError):
                continue
    return orders


def save_orders(orders: List[Order], filepath: str = None):
    """Save orders to a CSV file."""
    if filepath is None:
        filepath = ORDERS_FILE
    ensure_data_dir()
    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["order_id", "dish_id", "quantity", "sale_time", "settlement_price"])
        writer.writeheader()
        for order in orders:
            writer.writerow(order.to_dict())


def load_approximate_dishes(filepath: str = None) -> List[str]:
    """Load approximate dish names from a CSV file."""
    if filepath is None:
        filepath = APPROXIMATE_DISHES_FILE
    names = []
    if not os.path.exists(filepath):
        return names
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("name", "").strip()
            if name:
                names.append(name)
    return names


def get_next_dish_id(dishes: List[Dish]) -> int:
    """Generate the next available dish ID."""
    if not dishes:
        return 1
    return max(d.dish_id for d in dishes) + 1


def count_csv_rows(filepath: str) -> int:
    """Count the number of data rows in a CSV file."""
    if not os.path.exists(filepath):
        return 0
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
    return max(0, len(rows) - 1)  # Exclude header row
