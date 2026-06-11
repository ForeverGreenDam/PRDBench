"""Unit tests for data models."""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import Dish, Ingredient, Order, SimilarityGroup
from datetime import datetime


class TestDish:
    """Tests for the Dish model."""

    def test_dish_creation(self):
        dish = Dish(dish_id=1, name="Test Dish", category="Test Category", price=50.0, cooking_time=10)
        assert dish.dish_id == 1
        assert dish.name == "Test Dish"
        assert dish.category == "Test Category"
        assert dish.price == 50.0
        assert dish.cooking_time == 10

    def test_dish_to_dict(self):
        dish = Dish(dish_id=1, name="Test Dish", category="Test Category", price=50.0, cooking_time=10)
        d = dish.to_dict()
        assert d["dish_id"] == 1
        assert d["name"] == "Test Dish"
        assert d["category"] == "Test Category"
        assert d["price"] == 50.0
        assert d["cooking_time"] == 10

    def test_dish_str(self):
        dish = Dish(dish_id=1, name="Test Dish", category="Test Category", price=50.0, cooking_time=10)
        s = str(dish)
        assert "Test Dish" in s
        assert "1" in s


class TestIngredient:
    """Tests for the Ingredient model."""

    def test_ingredient_creation(self):
        ing = Ingredient(dish_id=1, ingredient_name="Beef", quantity=0.5, unit="kg", cost_per_unit=80.0)
        assert ing.dish_id == 1
        assert ing.ingredient_name == "Beef"
        assert ing.quantity == 0.5
        assert ing.unit == "kg"
        assert ing.cost_per_unit == 80.0
        assert ing.allergen == ""

    def test_total_cost(self):
        ing = Ingredient(dish_id=1, ingredient_name="Beef", quantity=0.5, unit="kg", cost_per_unit=80.0)
        assert ing.total_cost == 40.0

    def test_total_cost_zero(self):
        ing = Ingredient(dish_id=1, ingredient_name="Water", quantity=1.0, unit="L", cost_per_unit=0.0)
        assert ing.total_cost == 0.0

    def test_allergen_field(self):
        ing = Ingredient(dish_id=1, ingredient_name="Peanut", quantity=0.1, unit="kg", cost_per_unit=20.0, allergen="Peanut")
        assert ing.allergen == "Peanut"

    def test_to_dict(self):
        ing = Ingredient(dish_id=1, ingredient_name="Beef", quantity=0.5, unit="kg", cost_per_unit=80.0, allergen="")
        d = ing.to_dict()
        assert d["dish_id"] == 1
        assert d["ingredient_name"] == "Beef"
        assert d["quantity"] == 0.5
        assert d["unit"] == "kg"
        assert d["cost_per_unit"] == 80.0
        assert d["allergen"] == ""


class TestOrder:
    """Tests for the Order model."""

    def test_order_creation(self):
        order = Order(order_id=1, dish_id=1, quantity=10, sale_time=datetime(2024, 6, 15, 12, 0, 0), settlement_price=58.0)
        assert order.order_id == 1
        assert order.dish_id == 1
        assert order.quantity == 10
        assert order.settlement_price == 58.0

    def test_order_to_dict(self):
        order = Order(order_id=1, dish_id=1, quantity=10, sale_time=datetime(2024, 6, 15, 12, 0, 0), settlement_price=58.0)
        d = order.to_dict()
        assert d["order_id"] == 1
        assert d["dish_id"] == 1
        assert d["quantity"] == 10
        assert d["settlement_price"] == 58.0
        assert "2024-06-15" in d["sale_time"]


class TestSimilarityGroup:
    """Tests for the SimilarityGroup model."""

    def test_group_creation(self):
        group = SimilarityGroup(canonical_name="Test Group", members=[1, 2])
        assert group.canonical_name == "Test Group"
        assert group.members == [1, 2]
        assert group.total_orders == 0
        assert group.avg_price == 0.0
        assert group.fluctuation_coefficient == 0.0
