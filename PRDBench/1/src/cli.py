"""CLI utilities for interactive menus, tables, progress bars, and ASCII charts."""

import sys
import os
from typing import List, Optional, Callable

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn
    from rich.text import Text
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


# ─── Progress Bar ─────────────────────────────────────────────────

class TextProgressBar:
    """Simple text-based progress bar when rich is not available."""

    def __init__(self, total: int, description: str = "Processing"):
        self.total = total
        self.description = description
        self.current = 0
        self.bar_length = 40

    def update(self, n: int = 1):
        """Advance the progress bar by n steps."""
        self.current = min(self.current + n, self.total)
        self._draw()

    def _draw(self):
        """Draw the progress bar."""
        percent = self.current / self.total if self.total > 0 else 1.0
        filled = int(self.bar_length * percent)
        bar = "#" * filled + "-" * (self.bar_length - filled)
        sys.stdout.write(f"\r{self.description}: |{bar}| {self.current}/{self.total} ({percent*100:.0f}%)")
        sys.stdout.flush()
        if self.current >= self.total:
            sys.stdout.write("\n")
            sys.stdout.flush()

    def finish(self):
        """Complete the progress bar."""
        self.current = self.total
        self._draw()


def show_progress_bar(total: int, description: str = "Processing"):
    """Show a progress bar, returning a context manager or simple object."""
    if RICH_AVAILABLE:
        return RichProgressBar(total, description)
    return TextProgressBar(total, description)


class RichProgressBar:
    """Rich-based progress bar."""

    def __init__(self, total: int, description: str = "Processing"):
        self.total = total
        self.description = description
        self.progress = Progress(
            TextColumn("[bold blue]{task.description}"),
            BarColumn(bar_width=40),
            "[progress.percentage]{task.percentage:>3.0f}%",
            TimeElapsedColumn(),
            console=Console(file=sys.stderr),
        )
        self.task_id = None
        self._started = False

    def start(self):
        """Start the progress bar."""
        self._started = True
        self.progress.start()
        self.task_id = self.progress.add_task(self.description, total=self.total)

    def update(self, n: int = 1):
        """Advance the progress bar by n steps."""
        if not self._started:
            self.start()
        self.progress.update(self.task_id, advance=n)

    def finish(self):
        """Complete the progress bar."""
        if self._started:
            self.progress.update(self.task_id, completed=self.total)
            self.progress.stop()
            self._started = False

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.finish()


# ─── Table Display ─────────────────────────────────────────────────

def print_table(headers: List[str], rows: List[List], title: str = None):
    """Display a formatted text table."""
    if RICH_AVAILABLE:
        console = Console()
        table = Table(title=title, box=box.ROUNDED, header_style="bold cyan")
        for h in headers:
            table.add_column(str(h))
        for row in rows:
            table.add_row(*[str(cell) for cell in row])
        console.print(table)
    else:
        # Simple text table
        if title:
            print(f"\n{'=' * 60}")
            print(f"  {title}")
            print(f"{'=' * 60}")

        # Calculate column widths
        col_widths = [len(str(h)) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], len(str(cell)))

        # Print header
        header_line = " | ".join(str(h).ljust(col_widths[i]) for i, h in enumerate(headers))
        sep_line = "-+-".join("-" * col_widths[i] for i in range(len(headers)))
        print(header_line)
        print(sep_line)

        # Print rows
        for row in rows:
            row_line = " | ".join(str(cell).ljust(col_widths[i]) for i, cell in enumerate(row))
            print(row_line)

        if not title:
            print()


# ─── ASCII Chart ──────────────────────────────────────────────────

def print_ascii_bar_chart(data: List[dict], label_key: str, value_key: str, title: str = None, max_bar_width: int = 40):
    """Display a horizontal bar chart using ASCII characters."""
    if title:
        print(f"\n{'-' * 60}")
        print(f"  {title}")
        print(f"{'-' * 60}")

    if not data:
        print("  No data to display.")
        return

    values = [item[value_key] for item in data]
    max_value = max(values) if values else 1
    max_label_len = max(len(str(item[label_key])) for item in data)

    for item in data:
        label = str(item[label_key]).ljust(max_label_len)
        value = item[value_key]
        bar_len = int(value / max_value * max_bar_width) if max_value > 0 else 0
        bar = "#" * bar_len
        print(f"  {label} | {bar} {value}")

    print(f"{'-' * 60}")


def print_ascii_line_chart(data: List[dict], label_key: str, value_key: str, title: str = None,
                           width: int = 60, height: int = 10):
    """Display a simple ASCII line chart."""
    if title:
        print(f"\n{'-' * (width + 10)}")
        print(f"  {title}")
        print(f"{'-' * (width + 10)}")

    if not data:
        print("  No data to display.")
        return

    values = [item[value_key] for item in data]
    labels = [str(item[label_key]) for item in data]
    max_val = max(values) if values else 1
    min_val = min(values) if values else 0
    val_range = max_val - min_val if max_val != min_val else 1

    # Create chart grid
    grid = [[" " for _ in range(width)] for _ in range(height)]

    # Calculate positions
    n = len(values)
    if n <= 1:
        return

    for i, val in enumerate(values):
        x = int(i / (n - 1) * (width - 1)) if n > 1 else 0
        y = height - 1 - int((val - min_val) / val_range * (height - 1))
        y = max(0, min(height - 1, y))
        grid[y][x] = "*"

    # Connect dots with lines
    for i in range(n - 1):
        x1 = int(i / (n - 1) * (width - 1)) if n > 1 else 0
        y1_val = values[i]
        y1 = height - 1 - int((y1_val - min_val) / val_range * (height - 1))
        y1 = max(0, min(height - 1, y1))

        x2 = int((i + 1) / (n - 1) * (width - 1)) if n > 1 else 0
        y2_val = values[i + 1]
        y2 = height - 1 - int((y2_val - min_val) / val_range * (height - 1))
        y2 = max(0, min(height - 1, y2))

        # Bresenham-like line drawing
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            continue
        for s in range(1, steps):
            x = x1 + int(dx * s / steps)
            y = y1 + int(dy * s / steps)
            if 0 <= x < width and 0 <= y < height:
                grid[y][x] = "."

    # Print y-axis and chart
    for row_idx in range(height):
        val = min_val + val_range * (height - 1 - row_idx) / (height - 1) if height > 1 else min_val
        y_label = f"{val:6.0f} |"
        if row_idx == height - 1:
            y_label = f"{min_val:6.0f} |"
        elif row_idx == 0:
            y_label = f"{max_val:6.0f} |"
        print(f"{y_label}{''.join(grid[row_idx])}")

    # Print x-axis
    print(f"       {'-' * width}")

    # Print x-axis labels (show a few)
    if n <= 7:
        x_labels = labels
    else:
        step = n // 5
        indices = list(range(0, n, max(1, step)))
        x_labels_short = []
        for idx in range(n):
            if idx in indices:
                x_labels_short.append(labels[idx])
            else:
                x_labels_short.append("")
        x_labels = x_labels_short

    if n <= 7:
        label_str = ""
        for i, lbl in enumerate(labels):
            pos = int(i / (n - 1) * (width - 1)) if n > 1 else 0
            padding = pos - len(label_str) if pos >= len(label_str) else 1
            label_str += " " * max(1, padding) + lbl[:6]
        print(f"       {label_str}")
    print()


# ─── Menu Display ──────────────────────────────────────────────────

def print_main_menu():
    """Display the main menu."""
    if RICH_AVAILABLE:
        console = Console()
        text = Text()
        text.append("\n")
        panel = Panel(
            "[bold yellow]1.[/bold yellow] Dish Data Management\n"
            "[bold yellow]2.[/bold yellow] Ingredient Composition Analysis\n"
            "[bold yellow]3.[/bold yellow] Sales Data Analysis\n"
            "[bold yellow]4.[/bold yellow] Dish Similarity Matching\n"
            "[bold yellow]0.[/bold yellow] Exit",
            title="[bold cyan]Main Menu[/bold cyan]",
            subtitle="Please select a functional module",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(panel)
    else:
        print("\n" + "=" * 54)
        print("  Main Menu: Please select a functional module")
        print("=" * 54)
        print("  1. Dish Data Management")
        print("  2. Ingredient Composition Analysis")
        print("  3. Sales Data Analysis")
        print("  4. Dish Similarity Matching")
        print("  0. Exit")
        print("-" * 54)


def print_dish_management_menu():
    """Display the dish data management submenu."""
    if RICH_AVAILABLE:
        console = Console()
        panel = Panel(
            "[bold yellow]1.[/bold yellow] Add Dish\n"
            "[bold yellow]2.[/bold yellow] Delete Dish\n"
            "[bold yellow]3.[/bold yellow] Update Dish\n"
            "[bold yellow]4.[/bold yellow] Search Dish\n"
            "[bold yellow]5.[/bold yellow] Batch Import Dishes\n"
            "[bold yellow]6.[/bold yellow] Import Ingredients\n"
            "[bold yellow]7.[/bold yellow] Return to Main Menu",
            title="[bold cyan]Dish Data Management[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(panel)
    else:
        print("\n" + "-" * 40)
        print("  Dish Data Management")
        print("-" * 40)
        print("  1. Add Dish")
        print("  2. Delete Dish")
        print("  3. Update Dish")
        print("  4. Search Dish")
        print("  5. Batch Import Dishes")
        print("  6. Import Ingredients")
        print("  7. Return to Main Menu")
        print("-" * 40)


def print_search_menu():
    """Display the search submenu."""
    print("\nSearch by:")
    print("  1. ID")
    print("  2. Name")
    print("  3. Category")
    print("  0. Cancel")


def print_ingredient_menu():
    """Display the ingredient analysis submenu."""
    if RICH_AVAILABLE:
        console = Console()
        panel = Panel(
            "[bold yellow]1.[/bold yellow] Cost Structure Analysis\n"
            "[bold yellow]2.[/bold yellow] Allergen Identification\n"
            "[bold yellow]7.[/bold yellow] Return to Main Menu",
            title="[bold cyan]Ingredient Composition Analysis[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(panel)
    else:
        print("\n" + "-" * 40)
        print("  Ingredient Composition Analysis")
        print("-" * 40)
        print("  1. Cost Structure Analysis")
        print("  2. Allergen Identification")
        print("  7. Return to Main Menu")
        print("-" * 40)


def print_sales_menu():
    """Display the sales data analysis submenu."""
    if RICH_AVAILABLE:
        console = Console()
        panel = Panel(
            "[bold yellow]1.[/bold yellow] By Day\n"
            "[bold yellow]2.[/bold yellow] By Week\n"
            "[bold yellow]3.[/bold yellow] By Month\n"
            "[bold yellow]7.[/bold yellow] Return to Main Menu",
            title="[bold cyan]Sales Data Analysis[/bold cyan]",
            subtitle="Select time dimension",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(panel)
    else:
        print("\n" + "-" * 40)
        print("  Sales Data Analysis")
        print("-" * 40)
        print("  1. By Day")
        print("  2. By Week")
        print("  3. By Month")
        print("  7. Return to Main Menu")
        print("-" * 40)


def print_similarity_menu():
    """Display the similarity matching submenu."""
    if RICH_AVAILABLE:
        console = Console()
        panel = Panel(
            "[bold yellow]1.[/bold yellow] Run Similarity Matching\n"
            "[bold yellow]7.[/bold yellow] Return to Main Menu",
            title="[bold cyan]Dish Similarity Matching[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(panel)
    else:
        print("\n" + "-" * 40)
        print("  Dish Similarity Matching")
        print("-" * 40)
        print("  1. Run Similarity Matching")
        print("  7. Return to Main Menu")
        print("-" * 40)


def print_success(message: str):
    """Print a success message."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(f"[bold green][OK][/bold green] {message}")
    else:
        print(f"[OK] {message}")


def print_error(message: str):
    """Print an error message."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(f"[bold red][ERROR][/bold red] {message}")
    else:
        print(f"[ERROR] {message}")


def print_info(message: str):
    """Print an info message."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(f"[bold blue][INFO][/bold blue] {message}")
    else:
        print(f"[INFO] {message}")


def print_warning(message: str):
    """Print a warning message."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(f"[bold yellow][WARN][/bold yellow] {message}")
    else:
        print(f"[WARN] {message}")


def get_input(prompt: str = "Please select: ") -> str:
    """Get user input with a prompt."""
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return "__EOF__"


def confirm(prompt: str, default: str = "n") -> bool:
    """Ask for user confirmation."""
    options = "[Y/n]" if default == "y" else "[y/N]"
    response = get_input(f"{prompt} {options}: ").lower()
    if not response or response == "__eof__":
        response = default
    return response in ("y", "yes")
