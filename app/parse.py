import csv
from dataclasses import astuple, dataclass, fields
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as ec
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

PRODUCT_SELECTOR = ".card-body"
MORE_BUTTON_SELECTOR = ".ecomerce-items-scroll-more"
ACCEPT_COOKIES_XPATH = (
    "//*[@data-termly-part='banner-actions']//button[contains(., 'Accept')]"
)
WAIT_TIMEOUT = 10


@dataclass
class Product:
    title: str
    description: str
    price: float
    rating: int
    num_of_reviews: int


PRODUCT_FIELDS = [field.name for field in fields(Product)]


def create_driver() -> WebDriver:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(options=options)


def accept_cookies(driver: WebDriver) -> None:
    try:
        WebDriverWait(driver, 5).until(
            ec.element_to_be_clickable((By.XPATH, ACCEPT_COOKIES_XPATH))
        ).click()
    except TimeoutException:
        pass


def count_products(driver: WebDriver) -> int:
    return len(driver.find_elements(By.CSS_SELECTOR, PRODUCT_SELECTOR))


def click_more_until_end(driver: WebDriver) -> None:
    wait = WebDriverWait(driver, WAIT_TIMEOUT)
    while True:
        buttons = driver.find_elements(By.CSS_SELECTOR, MORE_BUTTON_SELECTOR)
        if not buttons or not buttons[0].is_displayed():
            return

        products_before = count_products(driver)
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", buttons[0]
        )
        buttons[0].click()
        try:
            wait.until(
                lambda current: count_products(current) > products_before
            )
        except TimeoutException:
            return


def parse_single_product(product_soup: Tag) -> Product:
    return Product(
        title=product_soup.select_one(".title")["title"],
        description=product_soup.select_one(".description").text,
        price=float(product_soup.select_one(".price").text.replace("$", "")),
        rating=len(product_soup.select(".ws-icon-star")),
        num_of_reviews=int(
            product_soup.select_one(".review-count").text.split()[0]
        ),
    )


def get_page_products(driver: WebDriver, url: str) -> list[Product]:
    driver.get(url)
    click_more_until_end(driver)
    soup = BeautifulSoup(driver.page_source, "html.parser")
    return [
        parse_single_product(product_soup)
        for product_soup in soup.select(PRODUCT_SELECTOR)
    ]


def write_products_to_csv(products: list[Product], output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(PRODUCT_FIELDS)
        writer.writerows(astuple(product) for product in products)


def get_all_products() -> None:
    with create_driver() as driver:
        driver.get(HOME_URL)
        accept_cookies(driver)

        for page_name, url in tqdm(PAGES.items(), desc="Scraping pages"):
            products = get_page_products(driver, url)
            write_products_to_csv(products, f"{page_name}.csv")


if __name__ == "__main__":
    get_all_products()
