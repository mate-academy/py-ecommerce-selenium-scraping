import csv
from dataclasses import astuple, dataclass, fields
from urllib.parse import urljoin

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait
from tqdm import tqdm

BASE_URL = "https://webscraper.io/"
HOME_URL = urljoin(BASE_URL, "test-sites/e-commerce/more/")

PAGES = {
    "home": HOME_URL,
    "computers": urljoin(HOME_URL, "computers"),
    "laptops": urljoin(HOME_URL, "computers/laptops"),
    "tablets": urljoin(HOME_URL, "computers/tablets"),
    "phones": urljoin(HOME_URL, "phones"),
    "touch": urljoin(HOME_URL, "phones/touch"),
}
WAIT_TIMEOUT = 10


@dataclass
class Product:
    title: str
    description: str
    price: float
    rating: int
    num_of_reviews: int


PRODUCT_FIELDS = [field.name for field in fields(Product)]


def create_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    return webdriver.Chrome(options=options)


def accept_cookies(driver: webdriver.Chrome) -> None:
    try:
        driver.find_element(By.CLASS_NAME, "acceptCookies").click()
    except NoSuchElementException:
        pass


def count_products(driver: webdriver.Chrome) -> int:
    return len(driver.find_elements(By.CLASS_NAME, "thumbnail"))


def load_all_products(driver: webdriver.Chrome) -> None:
    buttons = driver.find_elements(By.CLASS_NAME, "ecomerce-items-scroll-more")
    if not buttons:
        return

    more_button = buttons[0]
    while more_button.is_displayed():
        products_before = count_products(driver)
        more_button.click()
        WebDriverWait(driver, WAIT_TIMEOUT).until(
            lambda drv: count_products(drv) > products_before
            or not more_button.is_displayed()
        )


def parse_product(product: WebElement) -> Product:
    reviews = product.find_element(By.CLASS_NAME, "review-count").text
    return Product(
        title=product.find_element(By.CLASS_NAME, "title").get_attribute(
            "title"
        ),
        description=product.find_element(By.CLASS_NAME, "description").text,
        price=float(
            product.find_element(By.CLASS_NAME, "price").text.replace("$", "")
        ),
        rating=len(product.find_elements(By.CLASS_NAME, "ws-icon-star")),
        num_of_reviews=int(reviews.split()[0]),
    )


def scrape_page(driver: webdriver.Chrome, url: str) -> list[Product]:
    driver.get(url)
    accept_cookies(driver)
    load_all_products(driver)
    return [
        parse_product(product)
        for product in driver.find_elements(By.CLASS_NAME, "thumbnail")
    ]


def write_products_to_csv(products: list[Product], output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(PRODUCT_FIELDS)
        writer.writerows(astuple(product) for product in products)


def get_all_products() -> None:
    driver = create_driver()
    try:
        for page_name, url in tqdm(PAGES.items(), desc="Scraping pages"):
            products = scrape_page(driver, url)
            write_products_to_csv(products, f"{page_name}.csv")
    finally:
        driver.quit()


if __name__ == "__main__":
    get_all_products()
