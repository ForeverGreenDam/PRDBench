# Intelligent Analysis and Optimization System for Restaurant Supply Chains

This project is a Python-based command-line tool designed to provide restaurant enterprises with a comprehensive dish lifecycle management solution. By integrating fundamental dish data, ingredient composition, sales performance, and supply chain information, the system achieves dish cost analysis and supply chain optimization.

## Features

- **Dish Data Management**: CRUD operations for dish information (name, category, selling price, cooking time), plus CSV batch import
- **Ingredient Composition Analysis**: Upload ingredient lists, cost structure analysis (ingredient cost proportions and gross profit margin to one decimal place), allergen identification for the eight major allergen categories
- **Sales Data Analysis**: Order data import and sales trend analysis by day/week/month dimensions
- **Dish Similarity Matching**: Name-based similarity algorithm, approximate dish grouping, and statistical analysis of similar dish groups
- **Interactive CLI**: Main menu navigation, progress visualization (text progress bar), text tables and ASCII charts, error handling and confirmation mechanisms

## Environment Setup

### Prerequisites

- Python 3.7 or higher
- pip package manager

### Installation

1. Clone or download the project to your local machine.

2. Navigate to the project root directory:
   ```bash
   cd PRDBench/1
   ```

3. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   
   # Windows
   .venv\Scripts\activate
   
   # macOS / Linux
   source .venv/bin/activate
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## How to Run

Make sure you have set up the environment and installed dependencies as described above.

1. Prepare your data files in the `data/` directory:
   - `dishes.csv`: Basic dish information (dish_id, name, category, price, cooking_time)
   - `ingredients.csv`: Ingredient composition (dish_id, ingredient_name, quantity, unit, cost_per_unit, allergen)
   - `orders.csv`: Order data (order_id, dish_id, quantity, sale_time, settlement_price)
   - `approximate_dishes.csv`: (Optional) List of dish names for similarity matching

   Sample data files are included in the `data/` directory.

2. Start the program:
   ```bash
   python src/main.py
   ```

3. After starting, you will see an interactive main menu. Enter the number corresponding to the desired module and press Enter.

## Usage Guide

### Main Menu

When the program starts, the main menu offers the following options:
- **1. Dish Data Management** — Add, update, delete, search, and batch import dishes
- **2. Ingredient Composition Analysis** — Cost structure analysis and allergen identification
- **3. Sales Data Analysis** — Sales trend analysis by day, week, or month
- **4. Dish Similarity Matching** — Group and analyze similar dishes
- **0. Exit** — Exit the program

### Module 1: Dish Data Management

- **Add Dish**: Follow the prompts to enter dish name, category, selling price, and cooking time
- **Delete Dish**: Enter the dish ID to delete; a confirmation prompt will appear before deletion
- **Update Dish**: Enter the dish ID to update, then provide new values for name, category, price, and cooking time
- **Search Dish**: Search by ID, name, or category; results are displayed in a formatted table
- **Batch Import**: Provide the path to a CSV file with columns: name, category, price, cooking_time
- **Import Ingredients**: Provide the path to a CSV file with columns: dish_id, ingredient_name, quantity, unit, cost_per_unit, allergen

### Module 2: Ingredient Composition Analysis

- **Cost Structure Analysis**: Enter a dish ID to see detailed cost breakdown, ingredient cost proportions, and gross profit margin
- **Allergen Identification**: Automatically scans all ingredients and marks dishes containing crustaceans, nuts, eggs, soybeans, milk, fish, peanuts, or wheat allergens

### Module 3: Sales Data Analysis

- Select a time dimension (Day/Week/Month) to view sales trends
- Results are displayed in text tables and ASCII bar charts

### Module 4: Dish Similarity Matching

- Upload a list of approximate dish names (CSV file with a `name` column)
- Set a similarity threshold (0-100)
- The system matches similar dish names and groups them, then calculates cumulative order volume, weighted average settlement price, and sales fluctuation coefficient for each group

## Running Tests

This project uses `pytest` for unit testing.

In the project root directory, execute:

```bash
pytest tests/
```

The test framework will automatically discover and run all test cases in the `tests/` directory.

## Project Structure

```
PRDBench/1/
├── README.md                # Project documentation
├── requirements.txt         # Python dependencies
├── src/
│   ├── __init__.py
│   ├── main.py              # Program entry point
│   ├── models.py            # Data models (Dish, Ingredient, Order)
│   ├── services.py          # Business logic services
│   ├── cli.py               # CLI utilities (menus, tables, progress bars)
│   └── utils.py             # CSV I/O and helper functions
├── data/
│   ├── dishes.csv           # Initial dish data
│   ├── ingredients.csv      # Initial ingredient data
│   ├── orders.csv           # Initial order data
│   └── approximate_dishes.csv  # Sample similar dish names
└── tests/
    └── test_unit_tests.py   # Unit tests
```
