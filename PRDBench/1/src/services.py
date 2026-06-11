"""Business logic services for the Restaurant Supply Chain Analysis System."""

import math
from typing import List, Optional, Tuple
from collections import defaultdict
from datetime import datetime, timedelta

from .models import Dish, Ingredient, Order, SimilarityGroup
from .utils import load_dishes, save_dishes, load_ingredients, save_ingredients, load_orders, get_next_dish_id, count_csv_rows


# ─── Dish Data Management ─────────────────────────────────────────

class DishManager:
    """Service class for dish CRUD operations and batch import."""

    def __init__(self, dishes_file: str = None, ingredients_file: str = None):
        self.dishes_file = dishes_file
        self.ingredients_file = ingredients_file
        self.dishes: List[Dish] = load_dishes(dishes_file)
        self.ingredients: List[Ingredient] = load_ingredients(ingredients_file)

    def reload(self):
        """Reload data from files."""
        self.dishes = load_dishes(self.dishes_file)
        self.ingredients = load_ingredients(self.ingredients_file)

    def add_dish(self, name: str, category: str, price: float, cooking_time: int) -> Dish:
        """Add a new dish to the system."""
        self.reload()
        dish_id = get_next_dish_id(self.dishes)
        dish = Dish(dish_id=dish_id, name=name, category=category, price=price, cooking_time=cooking_time)
        self.dishes.append(dish)
        save_dishes(self.dishes, self.dishes_file)
        return dish

    def delete_dish(self, dish_id: int) -> bool:
        """Delete a dish by ID. Returns True if successful."""
        self.reload()
        for i, dish in enumerate(self.dishes):
            if dish.dish_id == dish_id:
                self.dishes.pop(i)
                save_dishes(self.dishes, self.dishes_file)
                # Also remove associated ingredients
                self.ingredients = [ing for ing in self.ingredients if ing.dish_id != dish_id]
                save_ingredients(self.ingredients, self.ingredients_file)
                return True
        return False

    def update_dish(self, dish_id: int, name: str = None, category: str = None,
                    price: float = None, cooking_time: int = None) -> Optional[Dish]:
        """Update dish information. Returns updated dish or None if not found."""
        self.reload()
        for dish in self.dishes:
            if dish.dish_id == dish_id:
                if name is not None:
                    dish.name = name
                if category is not None:
                    dish.category = category
                if price is not None:
                    dish.price = price
                if cooking_time is not None:
                    dish.cooking_time = cooking_time
                save_dishes(self.dishes, self.dishes_file)
                return dish
        return None

    def search_by_id(self, dish_id: int) -> Optional[Dish]:
        """Search for a dish by ID."""
        self.reload()
        for dish in self.dishes:
            if dish.dish_id == dish_id:
                return dish
        return None

    def search_by_name(self, name: str) -> List[Dish]:
        """Search dishes by name (fuzzy/substring match)."""
        self.reload()
        name_lower = name.lower()
        return [d for d in self.dishes if name_lower in d.name.lower()]

    def search_by_category(self, category: str) -> List[Dish]:
        """Search dishes by category (fuzzy/substring match)."""
        self.reload()
        cat_lower = category.lower()
        return [d for d in self.dishes if cat_lower in d.category.lower()]

    def batch_import_dishes(self, filepath: str) -> Tuple[int, int]:
        """Batch import dishes from a CSV file. Returns (imported, skipped)."""
        self.reload()
        imported = 0
        skipped = 0
        try:
            new_dishes = load_dishes(filepath)
            existing_ids = {d.dish_id for d in self.dishes}
            next_id = get_next_dish_id(self.dishes)
            for dish in new_dishes:
                # Reassign dish IDs
                if dish.dish_id in existing_ids or dish.dish_id <= 0:
                    dish.dish_id = next_id
                    next_id += 1
                else:
                    existing_ids.add(dish.dish_id)
                    next_id = max(next_id, dish.dish_id + 1)
                self.dishes.append(dish)
                imported += 1
            save_dishes(self.dishes, self.dishes_file)
        except Exception:
            raise
        return imported, skipped

    def import_ingredients(self, filepath: str) -> int:
        """Import ingredients from a CSV file. Returns count of imported rows."""
        self.reload()
        new_ingredients = load_ingredients(filepath)
        self.ingredients.extend(new_ingredients)
        save_ingredients(self.ingredients, self.ingredients_file)
        return len(new_ingredients)

    def get_all_dishes(self) -> List[Dish]:
        """Get all dishes."""
        self.reload()
        return self.dishes


# ─── Ingredient Composition Analysis ─────────────────────────────

ALLERGEN_KEYWORDS = {
    "Crustacean": ["shrimp", "prawn", "crab", "lobster", "crayfish", "crustacean", "shellfish", "scallop", "vermicelli"],
    "Nut": ["peanut", "almond", "walnut", "cashew", "pecan", "pistachio", "hazelnut", "macadamia", "nut", "peanut oil"],
    "Egg": ["egg", "egg white", "egg yolk", "mayonnaise", "meringue"],
    "Soybean": ["soy", "soybean", "soya", "tofu", "doubanjiang", "soy sauce", "miso", "edamame", "tempeh"],
    "Milk": ["milk", "cream", "butter", "cheese", "yogurt", "whey", "casein", "lactose", "dairy"],
    "Fish": ["fish", "perch", "cod", "salmon", "tuna", "tilapia", "bass", "anchovy", "sardine", "trout"],
    "Peanut": ["peanut", "peanut oil", "groundnut", "arachis"],
    "Wheat": ["wheat", "flour", "bread", "pasta", "noodle", "semolina", "spelt", "barley", "rye", "gluten"],
}


class IngredientAnalyzer:
    """Service class for ingredient cost analysis and allergen identification."""

    def __init__(self, dishes_file: str = None, ingredients_file: str = None):
        self.dishes_file = dishes_file
        self.ingredients_file = ingredients_file
        self.dishes = load_dishes(dishes_file)
        self.ingredients = load_ingredients(ingredients_file)

    def reload(self):
        """Reload data from files."""
        self.dishes = load_dishes(self.dishes_file)
        self.ingredients = load_ingredients(self.ingredients_file)

    def get_dish_cost(self, dish_id: int) -> Tuple[Optional[Dish], List[Ingredient], float]:
        """
        Calculate the total ingredient cost for a dish.
        Returns (dish, ingredients_list, total_cost).
        """
        self.reload()
        dish = None
        for d in self.dishes:
            if d.dish_id == dish_id:
                dish = d
                break
        if dish is None:
            return None, [], 0.0

        dish_ingredients = [ing for ing in self.ingredients if ing.dish_id == dish_id]
        total_cost = sum(ing.total_cost for ing in dish_ingredients)
        return dish, dish_ingredients, total_cost

    def get_cost_structure(self, dish_id: int) -> dict:
        """
        Get detailed cost structure for a dish.
        Returns dict with dish info, ingredient breakdown, total cost, and margin.
        """
        dish, ingredients, total_cost = self.get_dish_cost(dish_id)
        if dish is None:
            return {"error": f"Dish with ID {dish_id} not found."}

        ingredient_breakdown = []
        for ing in ingredients:
            cost = ing.total_cost
            proportion = (cost / total_cost * 100) if total_cost > 0 else 0
            ingredient_breakdown.append({
                "name": ing.ingredient_name,
                "quantity": ing.quantity,
                "unit": ing.unit,
                "cost_per_unit": ing.cost_per_unit,
                "total_cost": round(cost, 2),
                "proportion": round(proportion, 1),
            })

        gross_profit_margin = 0.0
        if dish.price > 0 and total_cost >= 0:
            gross_profit_margin = round((dish.price - total_cost) / dish.price * 100, 1)

        return {
            "dish_id": dish.dish_id,
            "dish_name": dish.name,
            "selling_price": dish.price,
            "total_ingredient_cost": round(total_cost, 2),
            "gross_profit_margin": gross_profit_margin,
            "ingredients": ingredient_breakdown,
        }

    def identify_allergens(self) -> List[dict]:
        """
        Scan all dishes for allergens based on ingredient data.
        Returns list of dicts with dish info and detected allergens.
        """
        self.reload()
        results = []
        # Group ingredients by dish
        dish_ingredients: dict = defaultdict(list)
        for ing in self.ingredients:
            dish_ingredients[ing.dish_id].append(ing)

        # Build a lookup of dish_id -> dish name
        dish_names = {d.dish_id: d.name for d in self.dishes}

        # Scan all dish IDs that have ingredients (including ones not in dishes table)
        for dish_id, dish_ings in dish_ingredients.items():
            detected_allergens = set()

            for ing in dish_ings:
                # Check ingredient name against allergen keywords
                ing_lower = ing.ingredient_name.lower()
                # Also check the explicit allergen field
                allergen_field = ing.allergen.lower().strip() if ing.allergen else ""

                for category, keywords in ALLERGEN_KEYWORDS.items():
                    for kw in keywords:
                        if kw in ing_lower or kw in allergen_field:
                            detected_allergens.add(category)

            if detected_allergens:
                dish_name = dish_names.get(dish_id, f"Unknown Dish (ID:{dish_id})")
                results.append({
                    "dish_id": dish_id,
                    "dish_name": dish_name,
                    "allergens": sorted(list(detected_allergens)),
                })

        return results


# ─── Sales Data Analysis ──────────────────────────────────────────

class SalesAnalyzer:
    """Service class for sales trend analysis."""

    def __init__(self, orders_file: str = None):
        self.orders_file = orders_file
        self.orders = load_orders(orders_file)

    def reload(self):
        """Reload data from files."""
        self.orders = load_orders(self.orders_file)

    def analyze_by_day(self) -> List[dict]:
        """Analyze sales by day. Returns list of daily summaries."""
        self.reload()
        daily = defaultdict(lambda: {"quantity": 0, "revenue": 0.0})
        for order in self.orders:
            day_key = order.sale_time.strftime("%Y-%m-%d")
            daily[day_key]["quantity"] += order.quantity
            daily[day_key]["revenue"] += order.quantity * order.settlement_price

        result = []
        for day in sorted(daily.keys()):
            result.append({
                "date": day,
                "total_quantity": daily[day]["quantity"],
                "total_revenue": round(daily[day]["revenue"], 2),
            })
        return result

    def analyze_by_week(self) -> List[dict]:
        """Analyze sales by week. Returns list of weekly summaries."""
        self.reload()
        weekly = defaultdict(lambda: {"quantity": 0, "revenue": 0.0})

        for order in self.orders:
            # Get ISO week number and year
            iso = order.sale_time.isocalendar()
            week_key = f"{iso[0]}-W{iso[1]:02d}"
            weekly[week_key]["quantity"] += order.quantity
            weekly[week_key]["revenue"] += order.quantity * order.settlement_price

        result = []
        for week in sorted(weekly.keys()):
            result.append({
                "week": week,
                "total_quantity": weekly[week]["quantity"],
                "total_revenue": round(weekly[week]["revenue"], 2),
            })
        return result

    def analyze_by_month(self) -> List[dict]:
        """Analyze sales by month. Returns list of monthly summaries."""
        self.reload()
        monthly = defaultdict(lambda: {"quantity": 0, "revenue": 0.0})

        for order in self.orders:
            month_key = order.sale_time.strftime("%Y-%m")
            monthly[month_key]["quantity"] += order.quantity
            monthly[month_key]["revenue"] += order.quantity * order.settlement_price

        result = []
        for month in sorted(monthly.keys()):
            month_name = datetime.strptime(month, "%Y-%m").strftime("%B %Y")
            result.append({
                "month": month_name,
                "total_quantity": monthly[month]["quantity"],
                "total_revenue": round(monthly[month]["revenue"], 2),
            })
        return result


# ─── Dish Similarity Matching ─────────────────────────────────────

class SimilarityMatcher:
    """Service class for dish similarity matching and analysis."""

    def __init__(self, dishes_file: str = None, orders_file: str = None):
        self.dishes_file = dishes_file
        self.orders_file = orders_file
        self.dishes = load_dishes(dishes_file)
        self.orders = load_orders(orders_file)

    def reload(self):
        """Reload data from files."""
        self.dishes = load_dishes(self.dishes_file)
        self.orders = load_orders(self.orders_file)

    def match_similar(self, approximate_names: List[str], threshold: int = 80) -> List[SimilarityGroup]:
        """
        Match similar dishes based on name fuzzy matching.
        Uses token set ratio via thefuzz for partial/fuzzy matching.
        """
        self.reload()
        try:
            from thefuzz import fuzz

            def fuzz_match(a, b):
                # Use token_set_ratio for best partial matching (e.g., "Braised Beef" vs "Braised Beef Noodles")
                return max(
                    fuzz.token_set_ratio(a.lower(), b.lower()),
                    fuzz.partial_ratio(a.lower(), b.lower()),
                )
        except ImportError:
            from difflib import SequenceMatcher

            def fuzz_match(a, b):
                return int(SequenceMatcher(None, a.lower(), b.lower()).ratio() * 100)

        groups: List[SimilarityGroup] = []
        matched_ids = set()

        dish_names = {d.dish_id: d.name for d in self.dishes}

        for approx_name in approximate_names:
            group_members = []
            for dish_id, dish_name in dish_names.items():
                if dish_id in matched_ids:
                    continue
                similarity = fuzz_match(approx_name, dish_name)
                if similarity >= threshold:
                    group_members.append(dish_id)
                    matched_ids.add(dish_id)

            if group_members:
                group = self._build_group(approx_name, group_members)
                groups.append(group)

        return groups

    def _build_group(self, canonical_name: str, member_ids: List[int]) -> SimilarityGroup:
        """Build a similarity group with statistics."""
        group = SimilarityGroup(canonical_name=canonical_name, members=member_ids)

        # Calculate total orders
        total_qty = 0
        total_revenue = 0.0
        prices = []

        for dish_id in member_ids:
            dish_orders = [o for o in self.orders if o.dish_id == dish_id]
            for order in dish_orders:
                total_qty += order.quantity
                total_revenue += order.quantity * order.settlement_price
                prices.append(order.settlement_price)

        group.total_orders = total_qty
        if total_qty > 0:
            group.avg_price = round(total_revenue / total_qty, 2)
        else:
            # Use dish listed price if no orders
            dish_prices = [d.price for d in self.dishes if d.dish_id in member_ids]
            if dish_prices:
                group.avg_price = round(sum(dish_prices) / len(dish_prices), 2)

        # Fluctuation coefficient (coefficient of variation of prices)
        if prices and group.avg_price > 0:
            if len(prices) == 1:
                group.fluctuation_coefficient = 0.0
            else:
                mean = sum(prices) / len(prices)
                variance = sum((p - mean) ** 2 for p in prices) / len(prices)
                std_dev = math.sqrt(variance)
                group.fluctuation_coefficient = round(std_dev / mean, 4)
        else:
            group.fluctuation_coefficient = 0.0

        return group
