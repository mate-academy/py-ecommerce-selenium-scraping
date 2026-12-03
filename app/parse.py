from dataclasses import dataclass, fields, astuple
import csv
from urllib.parse import urljoin
from selenium.webdriver.support.ui import WebDriverWait
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.webdriver import WebDriver
from bs4 import BeautifulSoup, Tag

BASE_URL = "https://webscraper.io/"
HOME_URL = urljoin(BASE_URL, "test-sites/e-commerce/more/")

_driver: WebDriver | None = None


def get_driver() -> WebDriver:
    return _driver


def set_driver(new_driver: WebDriver) -> None:
    global _driver
    _driver = new_driver


@dataclass
class Product:
    title: str
    description: str
    price: float
    rating: int
    num_of_reviews: int


PRODUCT_FIELDS = [field.name for field in fields(Product)]


def load_all_products(required_count: int) -> None:
    driver = get_driver()

    while len(driver.find_elements(By.CSS_SELECTOR, ".card")) < required_count:
        current_count = len(driver.find_elements(By.CSS_SELECTOR, ".card"))

        buttons = driver.find_elements(By.CSS_SELECTOR,
                                       ".ecomerce-items-scroll-more")

        if not buttons:
            break

        button = buttons[0]

        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});",
            button
        )

        driver.execute_script("arguments[0].click();", button)

        WebDriverWait(driver, 10).until(
            lambda d: len(
                d.find_elements(By.CSS_SELECTOR, ".card")
            ) > current_count
        )


def accept_cookies() -> None:
    driver = get_driver()

    buttons = driver.find_elements(By.XPATH, "//button[contains(., 'Accept')]")

    if buttons:
        buttons[0].click()


def parse_single_product(product: Tag) -> Product:
    rating_tag = product.select_one(".ratings p:not(.review-count)")

    rating = (
        int(
            rating_tag.get(
                "data-rating", len(rating_tag.select(".ws-icon-star"))
            )
        )
        if rating_tag
        else 0
    )
    return Product(
        title=product.select_one(".title")["title"],
        description=product.select_one(
            ".description"
        ).text.replace("\xa0", " "),
        price=float(
            product.select_one(".price").text.replace("$", "").strip()
        ),
        rating=rating,
        num_of_reviews=int(
            product.select_one(".review-count").text.split()[0]
        ),
    )


def get_single_page_product(page_soup: Tag) -> [Product]:
    products = page_soup.select(".card")
    return [parse_single_product(product) for product in products]


def write_products_to_csv(products: [Product], filename: str) -> None:
    with open(filename, "w") as f:
        writer = csv.writer(f)
        writer.writerow(PRODUCT_FIELDS)
        writer.writerows([astuple(product) for product in products])


def get_page_products() -> [Product]:
    driver = get_driver()
    page_source = driver.page_source

    page_soup = BeautifulSoup(page_source, "html.parser")
    products = get_single_page_product(page_soup)

    return products


def get_all_pages_products() -> [Product]:
    driver = get_driver()
    driver.get(HOME_URL)
    accept_cookies()
    write_products_to_csv(get_page_products(), "home.csv")

    computers = driver.find_element(
        By.CSS_SELECTOR, "a[href='/test-sites/e-commerce/more/computers']"
    )
    computers.click()
    write_products_to_csv(get_page_products(), "computers.csv")

    laptops = driver.find_element(
        By.CSS_SELECTOR,
        "a[href='/test-sites/e-commerce/more/computers/laptops']"
    )
    laptops.click()
    accept_cookies()
    load_all_products(117)
    write_products_to_csv(get_page_products(), "laptops.csv")

    tablets = driver.find_element(
        By.CSS_SELECTOR,
        "a[href='/test-sites/e-commerce/more/computers/tablets']"
    )
    driver.execute_script("arguments[0].click();", tablets)
    accept_cookies()
    load_all_products(21)
    write_products_to_csv(get_page_products(), "tablets.csv")

    phones = driver.find_element(
        By.CSS_SELECTOR, "a[href='/test-sites/e-commerce/more/phones']"
    )
    driver.execute_script("arguments[0].click();", phones)
    write_products_to_csv(get_page_products(), "phones.csv")

    touch = driver.find_element(
        By.CSS_SELECTOR, "a[href='/test-sites/e-commerce/more/phones/touch']"
    )
    touch.click()
    accept_cookies()
    load_all_products(9)
    write_products_to_csv(get_page_products(), "touch.csv")


def get_all_products() -> None:
    with webdriver.Chrome() as driver:
        set_driver(driver)
        get_all_pages_products()


if __name__ == "__main__":
    get_all_products()
