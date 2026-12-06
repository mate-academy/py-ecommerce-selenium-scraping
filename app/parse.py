from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Iterable, List
import csv
import re

from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver, WebElement

PRODUCT_CARD_SELECTOR = (
    "div.thumbnail, "
    "div.card.product-wrapper"
)


@dataclass
class Product:
    title: str
    price: float
    description: str
    rating: int
    reviews: int
    url: str


def _parse_price(raw_price: str) -> float:
    cleaned = re.sub(r"[^\d.]", "", raw_price)
    return float(cleaned) if cleaned else 0.0


def _parse_int(raw_text: str) -> int:
    match = re.search(r"\d+", raw_text)
    return int(match.group()) if match else 0


def parse_product_card(card: WebElement) -> Product:
    title_el = card.find_element(By.CSS_SELECTOR, "a.title")
    price_el = card.find_element(By.CSS_SELECTOR, "h4.price")
    desc_el = card.find_element(By.CSS_SELECTOR, "p.description")

    title = (title_el.get_attribute("title") or title_el.text or "").strip()
    url = title_el.get_attribute("href") or ""
    price = _parse_price(price_el.text)
    description = desc_el.text.strip()

    stars = card.find_elements(
        By.CSS_SELECTOR,
        (
            ".ratings span.ws-icon-star, "
            ".ratings .glyphicon-star, "
            ".ratings svg"
        ),
    )
    rating = len(stars)

    reviews = 0
    try:
        reviews_el = card.find_element(
            By.CSS_SELECTOR, ".ratings p.review-count"
        )
        reviews = _parse_int(reviews_el.text)
    except NoSuchElementException:
        pass

    return Product(
        title=title,
        price=price,
        description=description,
        rating=rating,
        reviews=reviews,
        url=url,
    )


def parse_current_page(driver: WebDriver) -> List[Product]:
    products: List[Product] = []
    cards = driver.find_elements(By.CSS_SELECTOR, PRODUCT_CARD_SELECTOR)

    for card in cards:
        try:
            products.append(parse_product_card(card))
        except StaleElementReferenceException:
            continue

    return products


def save_products_to_csv(
    products: Iterable[Product], output_path: Path
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [field.name for field in fields(Product)]

    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for item in products:
            writer.writerow(asdict(item))
