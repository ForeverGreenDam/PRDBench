#!/usr/bin/env python3
"""Main entry point for the Intelligent Restaurant Supply Chain Analysis System."""

import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services import DishManager, IngredientAnalyzer, SalesAnalyzer, SimilarityMatcher
from src.cli import (
    print_main_menu,
    print_dish_management_menu,
    print_search_menu,
    print_ingredient_menu,
    print_sales_menu,
    print_similarity_menu,
    print_table,
    print_ascii_bar_chart,
    print_success,
    print_error,
    print_info,
    print_warning,
    get_input,
    confirm,
    show_progress_bar,
)


def handle_dish_management(dish_mgr: DishManager):
    """Handle the Dish Data Management submenu."""
    while True:
        print_dish_management_menu()
        choice = get_input()

        if choice == "1":
            handle_add_dish(dish_mgr)
        elif choice == "2":
            handle_delete_dish(dish_mgr)
        elif choice == "3":
            handle_update_dish(dish_mgr)
        elif choice == "4":
            handle_search_dish(dish_mgr)
        elif choice == "5":
            handle_batch_import(dish_mgr)
        elif choice == "6":
            handle_import_ingredients(dish_mgr)
        elif choice in ("7", "0", "__EOF__", ""):
            break
        else:
            print_error("Invalid input, please try again.")


def handle_add_dish(dish_mgr: DishManager):
    """Handle adding a new dish."""
    print_info("Enter dish details:")
    name = get_input("Dish name: ")
    if not name:
        print_error("Dish name cannot be empty.")
        return
    category = get_input("Category: ")
    if not category:
        print_error("Category cannot be empty.")
        return
    try:
        price = float(get_input("Selling price: "))
        if price < 0:
            print_error("Price cannot be negative.")
            return
    except ValueError:
        print_error("Invalid price. Please enter a number.")
        return
    try:
        cooking_time = int(get_input("Cooking time (minutes): "))
        if cooking_time < 0:
            print_error("Cooking time cannot be negative.")
            return
    except ValueError:
        print_error("Invalid cooking time. Please enter an integer.")
        return

    dish = dish_mgr.add_dish(name, category, price, cooking_time)
    print_success(f"Add Successful: Dish '{dish.name}' (ID: {dish.dish_id}) added to '{dish.category}' with price {dish.price} and cooking time {dish.cooking_time} minutes.")


def handle_delete_dish(dish_mgr: DishManager):
    """Handle deleting a dish with confirmation."""
    dishes = dish_mgr.get_all_dishes()
    if not dishes:
        print_warning("No dishes available to delete.")
        return

    # Display all dishes
    headers = ["ID", "Name", "Category", "Price", "Cooking Time"]
    rows = [[str(d.dish_id), d.name, d.category, str(d.price), f"{d.cooking_time}min"] for d in dishes]
    print_table(headers, rows, "Current Dishes")

    try:
        dish_id = int(get_input("Enter the ID of the dish to delete: "))
    except ValueError:
        print_error("Invalid ID. Please enter a number.")
        return

    dish = dish_mgr.search_by_id(dish_id)
    if dish is None:
        print_error(f"No dish found with ID {dish_id}.")
        return

    if confirm(f"Are you sure you want to delete '{dish.name}' (ID: {dish_id})?", default="n"):
        if dish_mgr.delete_dish(dish_id):
            print_success(f"Dish '{dish.name}' has been deleted successfully.")
        else:
            print_error("Failed to delete dish.")
    else:
        print_info("Deletion cancelled.")


def handle_update_dish(dish_mgr: DishManager):
    """Handle updating dish information."""
    dishes = dish_mgr.get_all_dishes()
    if not dishes:
        print_warning("No dishes available to update.")
        return

    # Display all dishes
    headers = ["ID", "Name", "Category", "Price", "Cooking Time"]
    rows = [[str(d.dish_id), d.name, d.category, str(d.price), f"{d.cooking_time}min"] for d in dishes]
    print_table(headers, rows, "Current Dishes")

    try:
        dish_id = int(get_input("Enter the ID of the dish to update: "))
    except ValueError:
        print_error("Invalid ID.")
        return

    dish = dish_mgr.search_by_id(dish_id)
    if dish is None:
        print_error(f"No dish found with ID {dish_id}.")
        return

    print_info(f"Updating dish '{dish.name}'. Press Enter to keep current value.")
    new_name = get_input(f"New name [{dish.name}]: ")
    new_category = get_input(f"New category [{dish.category}]: ")
    new_price_str = get_input(f"New price [{dish.price}]: ")
    new_ct_str = get_input(f"New cooking time [{dish.cooking_time}]: ")

    name = new_name if new_name else None
    category = new_category if new_category else None
    price = float(new_price_str) if new_price_str else None
    ct = int(new_ct_str) if new_ct_str else None

    updated = dish_mgr.update_dish(dish_id, name=name, category=category, price=price, cooking_time=ct)
    if updated:
        print_success(f"Dish '{updated.name}' updated successfully.")
    else:
        print_error("Failed to update dish.")


def handle_search_dish(dish_mgr: DishManager):
    """Handle searching for dishes by name or category."""
    term = get_input("Enter search term (name or category): ")
    if not term:
        return

    # Try as ID first
    try:
        dish_id = int(term)
        dish = dish_mgr.search_by_id(dish_id)
        if dish:
            headers = ["ID", "Name", "Category", "Price", "Cooking Time"]
            rows = [[str(dish.dish_id), dish.name, dish.category, str(dish.price), f"{dish.cooking_time}min"]]
            print_table(headers, rows, "Search Result")
            return
    except ValueError:
        pass

    # Search by name and category
    name_results = dish_mgr.search_by_name(term)
    category_results = dish_mgr.search_by_category(term)
    # Merge and deduplicate
    seen_ids = set()
    results = []
    for d in name_results + category_results:
        if d.dish_id not in seen_ids:
            seen_ids.add(d.dish_id)
            results.append(d)

    if results:
        headers = ["ID", "Name", "Category", "Price", "Cooking Time"]
        rows = [[str(d.dish_id), d.name, d.category, str(d.price), f"{d.cooking_time}min"] for d in results]
        print_table(headers, rows, f"Search Results for '{term}'")
    else:
        print_warning("No data found.")


def handle_batch_import(dish_mgr: DishManager):
    """Handle batch importing dishes from CSV."""
    default_path = "data/dishes_to_import.csv"
    use_default = confirm(f"Use default path '{default_path}'?", default="y")

    if use_default:
        filepath = default_path
    else:
        filepath = get_input("Enter the CSV file path: ")

    if not filepath or not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return

    # Count rows for progress
    from src.utils import count_csv_rows
    total_rows = count_csv_rows(filepath)
    print_info(f"Found {total_rows} rows to import.")

    # Show progress bar during import
    progress = show_progress_bar(total_rows, "Importing dishes")
    try:
        if hasattr(progress, '__enter__'):
            with progress:
                imported, skipped = dish_mgr.batch_import_dishes(filepath)
        else:
            imported, skipped = dish_mgr.batch_import_dishes(filepath)
            progress.finish()
    except Exception as e:
        print_error(f"Import failed: {e}")
        return

    print_success(f"Batch import completed: {imported} dishes imported, {skipped} skipped.")


def handle_import_ingredients(dish_mgr: DishManager):
    """Handle importing ingredients from CSV."""
    default_path = "data/ingredients_to_import.csv"
    use_default = confirm(f"Use default path '{default_path}'?", default="y")

    if use_default:
        filepath = default_path
    else:
        filepath = get_input("Enter the CSV file path: ")

    if not filepath or not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return

    from src.utils import count_csv_rows
    total_rows = count_csv_rows(filepath)

    progress = show_progress_bar(total_rows, "Importing ingredients")
    try:
        if hasattr(progress, '__enter__'):
            with progress:
                count = dish_mgr.import_ingredients(filepath)
        else:
            count = dish_mgr.import_ingredients(filepath)
            progress.finish()
    except Exception as e:
        print_error(f"Import failed: {e}")
        return

    print_success(f"Successfully imported {count} ingredient records.")


def handle_ingredient_analysis(ingredient_analyzer: IngredientAnalyzer):
    """Handle the Ingredient Composition Analysis submenu."""
    while True:
        print_ingredient_menu()
        choice = get_input()

        if choice == "1":
            handle_cost_analysis(ingredient_analyzer)
        elif choice == "2":
            handle_allergen_identification(ingredient_analyzer)
        elif choice in ("7", "0", "__EOF__", ""):
            break
        else:
            print_error("Invalid input, please try again.")


def handle_cost_analysis(analyzer: IngredientAnalyzer):
    """Handle cost structure analysis for a dish."""
    try:
        dish_id = int(get_input("Enter dish ID for cost analysis: "))
    except ValueError:
        print_error("Invalid dish ID.")
        return

    result = analyzer.get_cost_structure(dish_id)
    if "error" in result:
        print_error(result["error"])
        return

    # Display dish summary
    print_info(f"Cost structure analysis for: {result['dish_name']} (ID: {result['dish_id']})")
    print(f"  Selling Price: ${result['selling_price']}")
    print(f"  Total Ingredient Cost: ${result['total_ingredient_cost']}")
    print(f"  Gross Profit Margin: {result['gross_profit_margin']}%")

    # Display ingredient breakdown as table
    if result["ingredients"]:
        headers = ["Ingredient", "Qty", "Unit", "Unit Cost", "Total Cost", "Cost %"]
        rows = []
        for ing in result["ingredients"]:
            rows.append([
                ing["name"],
                str(ing["quantity"]),
                ing["unit"],
                f"${ing['cost_per_unit']}",
                f"${ing['total_cost']}",
                f"{ing['proportion']}%",
            ])
        print_table(headers, rows, "Cost Composition Details")
    else:
        print_warning("No ingredient data found for this dish.")


def handle_allergen_identification(analyzer: IngredientAnalyzer):
    """Handle allergen identification across all dishes."""
    print_info("Scanning all dishes for allergens...")
    results = analyzer.identify_allergens()

    if not results:
        print_info("No allergens detected in any dish.")
        return

    # Display results as table
    headers = ["Dish ID", "Dish Name", "Detected Allergens"]
    rows = []
    for r in results:
        rows.append([str(r["dish_id"]), r["dish_name"], ", ".join(r["allergens"])])

    print_table(headers, rows, "Allergen Identification Results")
    print_warning("Note: Dishes containing the above allergens should be labeled accordingly.")


def handle_sales_analysis(sales_analyzer: SalesAnalyzer):
    """Handle the Sales Data Analysis submenu."""
    while True:
        print_sales_menu()
        choice = get_input()

        if choice == "1":
            handle_sales_by_day(sales_analyzer)
        elif choice == "2":
            handle_sales_by_week(sales_analyzer)
        elif choice == "3":
            handle_sales_by_month(sales_analyzer)
        elif choice in ("7", "0", "__EOF__", ""):
            break
        else:
            print_error("Invalid input, please try again.")


def handle_sales_by_day(analyzer: SalesAnalyzer):
    """Display daily sales analysis."""
    data = analyzer.analyze_by_day()
    if not data:
        print_warning("No order data available.")
        return

    # Display table
    headers = ["Date", "Quantity Sold", "Revenue ($)"]
    rows = []
    bar_data = []
    for item in data:
        rows.append([item["date"], str(item["total_quantity"]), f"${item['total_revenue']}"])
        bar_data.append({"label": item["date"], "value": item["total_quantity"]})

    print_table(headers, rows, "Sales Trend Analysis (Daily)")

    # Also show as ASCII chart
    print_ascii_bar_chart(bar_data, "label", "value", "Daily Sales Volume Chart")


def handle_sales_by_week(analyzer: SalesAnalyzer):
    """Display weekly sales analysis."""
    data = analyzer.analyze_by_week()
    if not data:
        print_warning("No order data available.")
        return

    headers = ["Week", "Quantity Sold", "Revenue ($)"]
    rows = []
    bar_data = []
    for item in data:
        rows.append([item["week"], str(item["total_quantity"]), f"${item['total_revenue']}"])
        bar_data.append({"label": item["week"], "value": item["total_quantity"]})

    print_table(headers, rows, "Sales Trend Analysis (Weekly)")

    print_ascii_bar_chart(bar_data, "label", "value", "Weekly Sales Volume Chart")


def handle_sales_by_month(analyzer: SalesAnalyzer):
    """Display monthly sales analysis."""
    data = analyzer.analyze_by_month()
    if not data:
        print_warning("No order data available.")
        return

    headers = ["Month", "Quantity Sold", "Revenue ($)"]
    rows = []
    bar_data = []
    for item in data:
        rows.append([item["month"], str(item["total_quantity"]), f"${item['total_revenue']}"])
        bar_data.append({"label": item["month"][:7], "value": item["total_quantity"]})

    print_table(headers, rows, "Sales Trend Analysis (Monthly)")

    print_ascii_bar_chart(bar_data, "label", "value", "Monthly Sales Volume Chart")


def handle_similarity_matching(matcher: SimilarityMatcher):
    """Handle the Dish Similarity Matching submenu."""
    while True:
        print_similarity_menu()
        choice = get_input()

        if choice == "1":
            handle_run_similarity(matcher)
        elif choice in ("7", "0", "__EOF__"):
            break
        else:
            print_error("Invalid input, please try again.")


def handle_run_similarity(matcher: SimilarityMatcher):
    """Run dish similarity matching."""
    default_path = "data/approximate_dishes.csv"
    use_default = confirm(f"Use default path '{default_path}'?", default="y")

    if use_default:
        filepath = default_path
    else:
        filepath = get_input("Enter the path to the approximate dishes CSV file: ")

    if not filepath or not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return

    # Get threshold
    try:
        threshold_str = get_input("Enter similarity threshold (0-100, default 80): ")
        threshold = int(threshold_str) if threshold_str else 80
        if threshold < 0 or threshold > 100:
            print_error("Threshold must be between 0 and 100.")
            return
    except ValueError:
        print_error("Invalid threshold value.")
        return

    from src.utils import load_approximate_dishes
    approx_names = load_approximate_dishes(filepath)

    if not approx_names:
        print_warning("No dish names found in the file.")
        return

    print_info(f"Loaded {len(approx_names)} approximate dish names.")
    print_info(f"Running similarity matching with threshold={threshold}%...")

    groups = matcher.match_similar(approx_names, threshold)

    if not groups:
        print_warning("No similar dish groups found.")
        return

    # Display results
    print_info(f"Found {len(groups)} similar dish group(s).")
    for i, group in enumerate(groups, 1):
        # Get member names
        member_names = []
        for mid in group.members:
            dish = matcher.dishes
            for d in dish:
                if d.dish_id == mid:
                    member_names.append(f"{d.name} (ID:{mid})")
                    break

        print(f"\n  Group {i}: '{group.canonical_name}'")
        print(f"    Members: {', '.join(member_names)}")
        print(f"    Cumulative Order Volume: {group.total_orders}")
        print(f"    Average Settlement Price: ${group.avg_price}")
        print(f"    Sales Fluctuation Coefficient: {group.fluctuation_coefficient}")

    # Summary table
    headers = ["Group", "Canonical Name", "Members", "Total Orders", "Avg Price", "Fluctuation"]
    rows = []
    for i, group in enumerate(groups, 1):
        member_names = []
        for mid in group.members:
            for d in matcher.dishes:
                if d.dish_id == mid:
                    member_names.append(d.name)
                    break
        rows.append([
            str(i),
            group.canonical_name,
            ", ".join(member_names),
            str(group.total_orders),
            f"${group.avg_price}",
            str(group.fluctuation_coefficient),
        ])
    print_table(headers, rows, "Similarity Matching Results")


def main():
    """Main program entry point."""
    # Initialize services
    dish_mgr = DishManager()
    ingredient_analyzer = IngredientAnalyzer()
    sales_analyzer = SalesAnalyzer()
    similarity_matcher = SimilarityMatcher()

    while True:
        print_main_menu()
        choice = get_input()

        if choice == "1":
            handle_dish_management(dish_mgr)
        elif choice == "2":
            handle_ingredient_analysis(ingredient_analyzer)
        elif choice == "3":
            handle_sales_analysis(sales_analyzer)
        elif choice == "4":
            handle_run_similarity(similarity_matcher)
        elif choice == "0" or choice == "__EOF__":
            print_info("Thank you for using the system. Goodbye!")
            break
        elif choice == "":
            # Empty input — just show menu again
            continue
        else:
            print_error("Invalid input, please try again.")


if __name__ == "__main__":
    main()
