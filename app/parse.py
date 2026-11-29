import csv
import os
import sys
from dataclasses import astuple, dataclass, fields
from urllib.parse import urljoin

from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.support.ui import WebDriverWait
from tqdm import tqdm


BASE_URL = "https://webscraper.io/"
HOME_URL = urljoin(BASE_URL, "test-sites/e-commerce/more/")

PAGES = {
    "home.csv": HOME_URL,
    "computers.csv": urljoin(HOME_URL, "computers"),
    "laptops.csv": urljoin(HOME_URL, "computers/laptops"),
    "tablets.csv": urljoin(HOME_URL, "computers/tablets"),
    "phones.csv": urljoin(HOME_URL, "phones"),
    "touch.csv": urljoin(HOME_URL, "phones/touch"),
}


@dataclass
class Product:
    title: str
    description: str
    price: float
    rating: int
    num_of_reviews: int


def create_driver(headless: bool = True) -> webdriver.Chrome:
    """Create and configure a Chrome WebDriver instance."""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    return webdriver.Chrome(options=options)


def accept_cookies(driver: webdriver.Chrome) -> None:
    """Dismiss the cookie consent banner if it appears on the page."""
    try:
        accept_btn = WebDriverWait(driver, 3).until(
            expected_conditions.element_to_be_clickable(
                (By.CLASS_NAME, "acceptCookies")
            )
        )
        accept_btn.click()
    except TimeoutException:
        pass


def expand_all_products(driver: webdriver.Chrome, page_label: str) -> None:
    """Click the 'More' button repeatedly until all products are loaded."""
    with tqdm(
        desc=f"Loading {page_label}",
        unit=" click",
        leave=False,
        file=sys.stdout,
    ) as pbar:
        while True:
            try:
                more_button = driver.find_element(
                    By.CSS_SELECTOR, "a.ecomerce-items-scroll-more"
                )
                if not more_button.is_displayed():
                    break

                prev_count = len(
                    driver.find_elements(By.CLASS_NAME, "thumbnail")
                )
                # Use JS click to avoid interception by overlapping banners
                driver.execute_script("arguments[0].click();", more_button)

                WebDriverWait(driver, 5).until(
                    lambda d: len(
                        d.find_elements(By.CLASS_NAME, "thumbnail")
                    ) > prev_count
                )
                pbar.update(1)
            except (
                NoSuchElementException,
                TimeoutException,
                StaleElementReferenceException,
            ):
                break


def parse_rating(card: WebElement) -> int:
    """Extract product rating via data-rating attribute or star icons."""
    # Check for data-rating attribute inside .ratings block
    rating_elements = card.find_elements(
        By.CSS_SELECTOR, ".ratings [data-rating]"
    )
    if rating_elements:
        return int(rating_elements[0].get_attribute("data-rating"))

    # Fallback: count filled star icons if data-rating is absent
    stars = card.find_elements(
        By.CSS_SELECTOR, ".ratings .ws-icon-star, .ratings .glyphicon-star"
    )
    return len(stars)


def parse_product_card(card: WebElement) -> Product:
    """Parse product attributes from a single HTML card using Selenium."""
    title_element = card.find_element(By.CLASS_NAME, "title")
    # Prefer the 'title' attribute since long names are truncated with '...'
    title = (
        title_element.get_attribute("title") or title_element.text
    ).strip()

    description = card.find_element(By.CLASS_NAME, "description").text.strip()

    price_text = card.find_element(By.CLASS_NAME, "price").text.strip()
    price = float(price_text.replace("$", ""))

    rating = parse_rating(card)

    reviews_elements = card.find_elements(
        By.CSS_SELECTOR, ".ratings .review-count, .ratings .pull-right"
    )
    reviews_text = (
        reviews_elements[0].text.strip() if reviews_elements else "0"
    )
    num_of_reviews = int(reviews_text.split()[0])

    return Product(
        title=title,
        description=description,
        price=price,
        rating=rating,
        num_of_reviews=num_of_reviews,
    )


def parse_single_page(
    driver: webdriver.Chrome, url: str, page_label: str
) -> list[Product]:
    """Open a page, load all paginated items, and return parsed products."""
    driver.get(url)
    accept_cookies(driver)
    expand_all_products(driver, page_label)

    product_cards = driver.find_elements(By.CLASS_NAME, "thumbnail")
    return [
        parse_product_card(card)
        for card in tqdm(
            product_cards,
            desc=f"Parsing {page_label}",
            unit=" item",
            leave=False,
            file=sys.stdout,
        )
    ]


def save_products_to_csv(filename: str, products: list[Product]) -> None:
    """Write a list of Product instances to a CSV file."""
    column_names = [field.name for field in fields(Product)]
    full_path = os.path.abspath(filename)
    with open(full_path, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(column_names)
        writer.writerows(astuple(product) for product in products)


def get_all_products() -> None:
    """Scrape all target e-commerce pages and save each to its CSV file."""
    driver = create_driver(headless=True)
    try:
        for filename, url in tqdm(
            PAGES.items(),
            desc="Overall progress",
            unit=" page",
            file=sys.stdout,
        ):
            products = parse_single_page(driver, url, filename)
            save_products_to_csv(filename, products)
    finally:
        driver.quit()


if __name__ == "__main__":
    get_all_products()
