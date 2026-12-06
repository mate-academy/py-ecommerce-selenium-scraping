import csv
import os.path
from pathlib import Path

import pytest

from app.main import get_all_products


TEST_DIR = Path(__file__).resolve().parent


@pytest.fixture(scope="session", autouse=True)
def run_scraper():
    get_all_products()


@pytest.mark.parametrize("page", ["home", "computers", "phones"])
def test_random_pages_csv_file_is_created(page):
    assert os.path.exists(f"{page}.csv")


@pytest.mark.parametrize("page", ["laptops", "tablets", "touch"])
def test_static_products_are_correct(page):
    correct_path = TEST_DIR / f"correct_{page}.csv"
    result_path = Path(f"{page}.csv")
    with correct_path.open() as correct_file, result_path.open() as result_file:
        correct_rows = list(csv.DictReader(correct_file))
        result_rows = list(csv.DictReader(result_file))

    assert len(correct_rows) == len(result_rows)
    for correct_row, result_row in zip(correct_rows, result_rows):
        for field, expected_value in correct_row.items():
            result_field = "reviews" if field == "num_of_reviews" else field
            assert expected_value == result_row[result_field]
