"""Unit tests for business logic services."""

import pytest
import sys
import os
import tempfile
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import Dish, Ingredient, Order, SimilarityGroup
from src.services import DishManager, IngredientAnalyzer, SalesAnalyzer, SimilarityMatcher
from src.utils import (
    load_dishes, save_dishes, load_ingredients, save_ingredients,
    load_orders, save_orders, load_approximate_dishes,
    get_next_dish_id, count_csv_rows, ensure_data_dir
)
from src.services import ALLERGEN_KEYWORDS


class TestDishManager:
    """Tests for the DishManager service."""

    def setup_method(self):
        """Create temporary files for testing."""
        self.tmp_dir = tempfile.mkdtemp()
        self.dishes_file = os.path.join(self.tmp_dir, "dishes.csv")
        self.ingredients_file = os.path.join(self.tmp_dir, "ingredients.csv")
        # Create empty files
        save_dishes([], self.dishes_file)
        save_ingredients([], self.ingredients_file)
        self.mgr = DishManager(dishes_file=self.dishes_file, ingredients_file=self.ingredients_file)

    def test_add_dish(self):
        dish = self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        assert dish.name == "Test Dish A"
        assert dish.category == "Test Category"
        assert dish.price == 50.0
        assert dish.cooking_time == 10
        assert dish.dish_id == 1

    def test_add_multiple_dishes(self):
        d1 = self.mgr.add_dish("Dish 1", "Cat A", 10.0, 5)
        d2 = self.mgr.add_dish("Dish 2", "Cat B", 20.0, 10)
        assert d1.dish_id == 1
        assert d2.dish_id == 2
        all_dishes = self.mgr.get_all_dishes()
        assert len(all_dishes) == 2

    def test_delete_dish(self):
        self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        result = self.mgr.delete_dish(1)
        assert result is True
        assert self.mgr.search_by_id(1) is None

    def test_delete_nonexistent_dish(self):
        result = self.mgr.delete_dish(999)
        assert result is False

    def test_update_dish(self):
        self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        updated = self.mgr.update_dish(1, price=60.0)
        assert updated is not None
        assert updated.price == 60.0
        # Verify persistence
        dish = self.mgr.search_by_id(1)
        assert dish.price == 60.0

    def test_update_nonexistent_dish(self):
        result = self.mgr.update_dish(999, name="New Name")
        assert result is None

    def test_search_by_id(self):
        self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        dish = self.mgr.search_by_id(1)
        assert dish is not None
        assert dish.name == "Test Dish A"

    def test_search_by_id_not_found(self):
        dish = self.mgr.search_by_id(999)
        assert dish is None

    def test_search_by_name(self):
        self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        self.mgr.add_dish("Test Dish B", "Other Category", 30.0, 15)
        results = self.mgr.search_by_name("Test Dish")
        assert len(results) == 2

    def test_search_by_name_no_match(self):
        self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        results = self.mgr.search_by_name("Nonexistent")
        assert len(results) == 0

    def test_search_by_category(self):
        self.mgr.add_dish("Dish 1", "Test Category", 50.0, 10)
        self.mgr.add_dish("Dish 2", "Other Category", 30.0, 15)
        results = self.mgr.search_by_category("Test")
        assert len(results) == 1
        assert results[0].name == "Dish 1"

    def test_search_by_category_no_match(self):
        self.mgr.add_dish("Dish 1", "Test Category", 50.0, 10)
        results = self.mgr.search_by_category("Nonexistent")
        assert len(results) == 0

    def test_batch_import(self):
        import_csv = os.path.join(self.tmp_dir, "import.csv")
        with open(import_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["name", "category", "price", "cooking_time"])
            writer.writeheader()
            writer.writerow({"name": "Spicy Crab", "category": "Seafood", "price": "128", "cooking_time": "35"})
            writer.writerow({"name": "Garlic Scallops", "category": "Seafood", "price": "78", "cooking_time": "25"})
            writer.writerow({"name": "Steamed Perch", "category": "River Fresh", "price": "88", "cooking_time": "20"})

        imported, skipped = self.mgr.batch_import_dishes(import_csv)
        assert imported == 3
        assert skipped == 0
        all_dishes = self.mgr.get_all_dishes()
        assert len(all_dishes) == 3

    def test_import_ingredients(self):
        self.mgr.add_dish("Test Dish A", "Test Category", 50.0, 10)
        ing_csv = os.path.join(self.tmp_dir, "ing.csv")
        with open(ing_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["dish_id", "ingredient_name", "quantity", "unit", "cost_per_unit", "allergen"])
            writer.writeheader()
            writer.writerow({"dish_id": "1", "ingredient_name": "Beef", "quantity": "0.5", "unit": "kg", "cost_per_unit": "80", "allergen": ""})

        count = self.mgr.import_ingredients(ing_csv)
        assert count == 1


class TestIngredientAnalyzer:
    """Tests for the IngredientAnalyzer service."""

    def setup_method(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.dishes_file = os.path.join(self.tmp_dir, "dishes.csv")
        self.ingredients_file = os.path.join(self.tmp_dir, "ingredients.csv")
        # Create test data
        dishes = [Dish(dish_id=1, name="Test Dish A", category="Test", price=60.0, cooking_time=10)]
        ingredients = [
            Ingredient(dish_id=1, ingredient_name="Beef", quantity=0.5, unit="kg", cost_per_unit=80.0, allergen=""),
            Ingredient(dish_id=1, ingredient_name="Chili", quantity=0.05, unit="kg", cost_per_unit=15.0, allergen=""),
            Ingredient(dish_id=1, ingredient_name="Spices", quantity=0.02, unit="kg", cost_per_unit=50.0, allergen=""),
        ]
        save_dishes(dishes, self.dishes_file)
        save_ingredients(ingredients, self.ingredients_file)
        self.analyzer = IngredientAnalyzer(dishes_file=self.dishes_file, ingredients_file=self.ingredients_file)

    def test_get_dish_cost(self):
        dish, ingredients, total_cost = self.analyzer.get_dish_cost(1)
        assert dish is not None
        assert dish.name == "Test Dish A"
        # Beef: 0.5*80=40, Chili: 0.05*15=0.75, Spices: 0.02*50=1.0 => Total=41.75
        assert abs(total_cost - 41.75) < 0.01

    def test_get_dish_cost_nonexistent(self):
        dish, ingredients, total_cost = self.analyzer.get_dish_cost(999)
        assert dish is None

    def test_cost_structure(self):
        result = self.analyzer.get_cost_structure(1)
        assert "error" not in result
        assert result["dish_name"] == "Test Dish A"
        assert result["selling_price"] == 60.0
        assert abs(result["total_ingredient_cost"] - 41.75) < 0.01
        # Gross margin: (60 - 41.75) / 60 * 100 = 30.4%
        assert abs(result["gross_profit_margin"] - 30.4) < 0.5
        assert len(result["ingredients"]) == 3

    def test_cost_structure_not_found(self):
        result = self.analyzer.get_cost_structure(999)
        assert "error" in result

    def test_allergen_identification_soybean(self):
        # Add soybean-containing ingredient
        ingredients = load_ingredients(self.ingredients_file)
        ingredients.append(Ingredient(dish_id=1, ingredient_name="Tofu", quantity=0.4, unit="kg", cost_per_unit=8.0, allergen="Soybean"))
        save_ingredients(ingredients, self.ingredients_file)
        self.analyzer.reload()

        results = self.analyzer.identify_allergens()
        assert len(results) >= 1
        # Should detect Soybean in dish 1
        allergens_found = [r for r in results if r["dish_id"] == 1]
        assert len(allergens_found) > 0
        assert "Soybean" in allergens_found[0]["allergens"]

    def test_allergen_identification_peanut(self):
        ingredients = load_ingredients(self.ingredients_file)
        ingredients.append(Ingredient(dish_id=1, ingredient_name="Peanut Oil", quantity=0.05, unit="L", cost_per_unit=40.0, allergen="Peanut"))
        save_ingredients(ingredients, self.ingredients_file)
        self.analyzer.reload()

        results = self.analyzer.identify_allergens()
        allergens_found = [r for r in results if r["dish_id"] == 1]
        assert len(allergens_found) > 0
        all_allergens = allergens_found[0]["allergens"]
        assert "Peanut" in all_allergens or "Nut" in all_allergens

    def test_allergen_no_allergens(self):
        results = self.analyzer.identify_allergens()
        # Test dish has Beef, Chili, Spices — no allergens
        assert len(results) == 0

    def test_allergen_by_keyword(self):
        ingredients = load_ingredients(self.ingredients_file)
        ingredients.append(Ingredient(dish_id=1, ingredient_name="egg", quantity=2, unit="pcs", cost_per_unit=1.5, allergen=""))
        save_ingredients(ingredients, self.ingredients_file)
        self.analyzer.reload()

        results = self.analyzer.identify_allergens()
        allergens_found = [r for r in results if r["dish_id"] == 1]
        assert len(allergens_found) > 0
        assert "Egg" in allergens_found[0]["allergens"]


class TestSalesAnalyzer:
    """Tests for the SalesAnalyzer service."""

    def setup_method(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.orders_file = os.path.join(self.tmp_dir, "orders.csv")
        from datetime import datetime
        orders = [
            Order(order_id=1, dish_id=1, quantity=30, sale_time=datetime(2024, 6, 1, 12, 0, 0), settlement_price=58.0),
            Order(order_id=2, dish_id=1, quantity=40, sale_time=datetime(2024, 6, 10, 18, 0, 0), settlement_price=58.0),
            Order(order_id=3, dish_id=2, quantity=30, sale_time=datetime(2024, 6, 20, 12, 0, 0), settlement_price=22.0),
            Order(order_id=4, dish_id=1, quantity=50, sale_time=datetime(2024, 7, 5, 12, 0, 0), settlement_price=58.0),
            Order(order_id=5, dish_id=2, quantity=50, sale_time=datetime(2024, 7, 10, 18, 0, 0), settlement_price=22.0),
            Order(order_id=6, dish_id=1, quantity=50, sale_time=datetime(2024, 7, 20, 12, 0, 0), settlement_price=58.0),
        ]
        save_orders(orders, self.orders_file)
        self.analyzer = SalesAnalyzer(orders_file=self.orders_file)

    def test_analyze_by_day(self):
        results = self.analyzer.analyze_by_day()
        assert len(results) == 6
        # Each order is on a different day
        for r in results:
            assert "date" in r
            assert "total_quantity" in r
            assert "total_revenue" in r

    def test_analyze_by_week(self):
        results = self.analyzer.analyze_by_week()
        assert len(results) > 0
        for r in results:
            assert "week" in r
            assert "total_quantity" in r
            assert "total_revenue" in r

    def test_analyze_by_month(self):
        results = self.analyzer.analyze_by_month()
        assert len(results) == 2  # June and July
        # June: 30 + 40 + 30 = 100
        june = [r for r in results if "June" in r["month"]]
        assert len(june) == 1
        assert june[0]["total_quantity"] == 100
        # July: 50 + 50 + 50 = 150
        july = [r for r in results if "July" in r["month"]]
        assert len(july) == 1
        assert july[0]["total_quantity"] == 150

    def test_analyze_by_month_revenue(self):
        results = self.analyzer.analyze_by_month()
        june = [r for r in results if "June" in r["month"]][0]
        july = [r for r in results if "July" in r["month"]][0]
        # June revenue: 30*58 + 40*58 + 30*22 = 1740 + 2320 + 660 = 4720
        assert june["total_revenue"] == 4720.0
        # July revenue: 50*58 + 50*22 + 50*58 = 2900 + 1100 + 2900 = 6900
        assert july["total_revenue"] == 6900.0

    def test_analyze_empty(self):
        analyzer = SalesAnalyzer(orders_file=os.path.join(self.tmp_dir, "nonexistent.csv"))
        results = analyzer.analyze_by_month()
        assert results == []


class TestSimilarityMatcher:
    """Tests for the SimilarityMatcher service."""

    def setup_method(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.dishes_file = os.path.join(self.tmp_dir, "dishes.csv")
        self.orders_file = os.path.join(self.tmp_dir, "orders.csv")
        dishes = [
            Dish(dish_id=1, name="Braised Beef", category="Chuan Cuisine", price=58.0, cooking_time=45),
            Dish(dish_id=2, name="Mapo Tofu", category="Chuan Cuisine", price=22.0, cooking_time=10),
        ]
        save_dishes(dishes, self.dishes_file)
        save_orders([], self.orders_file)
        self.matcher = SimilarityMatcher(dishes_file=self.dishes_file, orders_file=self.orders_file)

    def test_match_similar_high_threshold(self):
        approx = ["Braised Beef Noodles", "Cola Chicken Wings"]
        groups = self.matcher.match_similar(approx, threshold=80)
        # "Braised Beef Noodles" should match "Braised Beef" at high threshold
        assert len(groups) >= 1

    def test_match_similar_low_threshold(self):
        approx = ["Braised Beef Noodles"]
        groups = self.matcher.match_similar(approx, threshold=10)
        # At very low threshold, nearly everything matches
        assert len(groups) >= 1

    def test_match_none(self):
        approx = ["Completely Different Name"]
        groups = self.matcher.match_similar(approx, threshold=100)
        # At 100% threshold, only exact matches
        assert len(groups) == 0

    def test_match_fuzzy(self):
        approx = ["Braised Beef Noodles"]
        groups = self.matcher.match_similar(approx, threshold=60)
        # "Braised Beef Noodles" should match "Braised Beef" at reasonable threshold
        assert len(groups) >= 1


class TestAllergenKeywords:
    """Tests for allergen keyword mappings."""

    def test_crustacean_keywords(self):
        assert "shrimp" in ALLERGEN_KEYWORDS["Crustacean"]
        assert "crab" in ALLERGEN_KEYWORDS["Crustacean"]

    def test_nut_keywords(self):
        assert "peanut" in ALLERGEN_KEYWORDS["Nut"]
        assert "almond" in ALLERGEN_KEYWORDS["Nut"]

    def test_egg_keywords(self):
        assert "egg" in ALLERGEN_KEYWORDS["Egg"]

    def test_soybean_keywords(self):
        assert "soy" in ALLERGEN_KEYWORDS["Soybean"]
        assert "tofu" in ALLERGEN_KEYWORDS["Soybean"]

    def test_milk_keywords(self):
        assert "milk" in ALLERGEN_KEYWORDS["Milk"]
        assert "cheese" in ALLERGEN_KEYWORDS["Milk"]

    def test_fish_keywords(self):
        assert "fish" in ALLERGEN_KEYWORDS["Fish"]

    def test_peanut_keywords(self):
        assert "peanut" in ALLERGEN_KEYWORDS["Peanut"]

    def test_wheat_keywords(self):
        assert "wheat" in ALLERGEN_KEYWORDS["Wheat"]
        assert "flour" in ALLERGEN_KEYWORDS["Wheat"]


class TestUtils:
    """Tests for utility functions."""

    def test_get_next_dish_id_empty(self):
        from src.utils import get_next_dish_id
        assert get_next_dish_id([]) == 1

    def test_get_next_dish_id_with_dishes(self):
        from src.utils import get_next_dish_id
        dishes = [Dish(dish_id=5, name="Test", category="Test", price=10.0, cooking_time=5)]
        assert get_next_dish_id(dishes) == 6

    def test_count_csv_rows(self):
        tmp = tempfile.mkdtemp()
        fpath = os.path.join(tmp, "test.csv")
        with open(fpath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["header1", "header2"])
            writer.writerow(["data1", "data2"])
            writer.writerow(["data3", "data4"])
        assert count_csv_rows(fpath) == 2

    def test_count_csv_rows_empty(self):
        assert count_csv_rows("/nonexistent/file.csv") == 0

    def test_load_approximate_dishes(self):
        tmp = tempfile.mkdtemp()
        fpath = os.path.join(tmp, "approx.csv")
        with open(fpath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["name"])
            writer.writeheader()
            writer.writerow({"name": "Braised Beef Noodles"})
            writer.writerow({"name": "Cola Chicken Wings"})
        names = load_approximate_dishes(fpath)
        assert len(names) == 2
        assert "Braised Beef Noodles" in names

    def test_ensure_data_dir(self):
        tmp = os.path.join(tempfile.mkdtemp(), "subdir")
        # ensure_data_dir uses DATA_DIR; test that it doesn't error
        ensure_data_dir()
