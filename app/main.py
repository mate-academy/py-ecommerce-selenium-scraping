from pathlib import Path
from typing import Dict, List, Optional
import time

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.support.ui import WebDriverWait
from tqdm import tqdm

from app.parse import (
    PRODUCT_CARD_SELECTOR,
    Product,
    parse_current_page,
    save_products_to_csv,
)

BASE_URL = "https://webscraper.io/test-sites/e-commerce/more"

PAGE_ENDPOINTS: Dict[str, str] = {
    "home": f"{BASE_URL}",
    "computers": f"{BASE_URL}/computers",
    "laptops": f"{BASE_URL}/computers/laptops",
    "tablets": f"{BASE_URL}/computers/tablets",
    "phones": f"{BASE_URL}/phones",
    "touch": f"{BASE_URL}/phones/touch",
}


def create_driver(headless: bool = True) -> WebDriver:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)
    return driver


def dismiss_cookies_if_present(
    driver: WebDriver, timeout: float = 3.0
) -> None:
    cookie_selectors = [
        "button.acceptCookie",
        "#cookie-accept",
        "a.acceptCookie",
        "[data-testid='accept-cookies']",
    ]
    for selector in cookie_selectors:
        try:
            btn = WebDriverWait(driver, timeout).until(
                expected_conditions.element_to_be_clickable(
                    (By.CSS_SELECTOR, selector)
                )
            )
            btn.click()
            time.sleep(0.2)
            return
        except TimeoutException:
            continue


def _find_load_more_button(driver: WebDriver) -> Optional[WebElement]:
    selectors = [
        "button.btn-primary",
        "a.btn-primary",
        "button.btn-default",
        "a.btn-default",
        "button[class*='more']",
        "a[class*='more']",
    ]
    for selector in selectors:
        elements = driver.find_elements(By.CSS_SELECTOR, selector)
        for el in elements:
            label = (el.text or "").strip().lower()
            if "more" in label and el.is_displayed() and el.is_enabled():
                return el
    return None


def scrape_page(
    driver: WebDriver,
    url: str,
    page_name: str,
    wait_timeout: float = 10.0,
) -> List[Product]:
    driver.get(url)
    dismiss_cookies_if_present(driver, timeout=2.0)

    WebDriverWait(driver, wait_timeout).until(
        expected_conditions.presence_of_element_located(
            (By.CSS_SELECTOR, PRODUCT_CARD_SELECTOR)
        )
    )

    with tqdm(
        desc=f"Paginating {page_name}", unit="click", leave=False
    ) as pbar:
        while True:
            more_btn = _find_load_more_button(driver)
            if more_btn is None:
                break

            current_count = len(
                driver.find_elements(By.CSS_SELECTOR, PRODUCT_CARD_SELECTOR)
            )

            try:
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});",
                    more_btn,
                )
                time.sleep(0.2)
                more_btn.click()
            except ElementClickInterceptedException:
                dismiss_cookies_if_present(driver, timeout=1.0)
                driver.execute_script("arguments[0].click();", more_btn)
            except NoSuchElementException:
                break

            try:
                WebDriverWait(driver, wait_timeout).until(
                    lambda d: (
                        len(
                            d.find_elements(
                                By.CSS_SELECTOR, PRODUCT_CARD_SELECTOR
                            )
                        )
                        > current_count
                        or _find_load_more_button(d) is None
                    )
                )
            except TimeoutException:
                break

            time.sleep(0.25)
            pbar.update(1)

    return parse_current_page(driver)


def get_all_products(
    output_dir: Path = Path("."), headless: bool = True
) -> Dict[str, List[Product]]:
    results: Dict[str, List[Product]] = {}
    driver = create_driver(headless=headless)

    try:
        page_bar = tqdm(
            PAGE_ENDPOINTS.items(), desc="Scraping pages", unit="page"
        )
        for page_name, url in page_bar:
            page_bar.set_postfix_str(page_name)
            products = scrape_page(driver, url, page_name)
            csv_path = output_dir / f"{page_name}.csv"
            save_products_to_csv(products, csv_path)
            results[page_name] = products
    finally:
        driver.quit()

    return results


if __name__ == "__main__":
    get_all_products(output_dir=Path("."), headless=True)
