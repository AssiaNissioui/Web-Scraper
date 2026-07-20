"""
Scraper professionnel - BeautifulSoup + Selenium
=================================================
- Selenium: pilote un navigateur pour charger les pages avec JavaScript.
- BeautifulSoup: parse le HTML final pour extraire les donnees.

Exemple: extraire des annonces de produits (nom, prix, lien) depuis une page.
Adapter les selecteurs CSS a la structure reelle du site cible.
"""
import csv
import logging
import time
from dataclasses import dataclass, asdict
from typing import List

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("scraper")


@dataclass
class Listing:
    title: str
    price: str
    link: str


class SeleniumBrowser:
    """Encapsule le driver Selenium (context manager)."""

    def __init__(self, headless: bool = True):
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        self.driver = webdriver.Chrome(options=options)

    def __enter__(self):
        return self.driver

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.driver.quit()

    def load_page(self, url: str, wait_selector: str = None, timeout: int = 10):
        self.driver.get(url)
        if wait_selector:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector))
            )
        return self.driver.page_source


class ListingScraper:
    """Extrait les annonces d'une page HTML avec BeautifulSoup."""

    def __init__(self, item_selector: str, title_selector: str, price_selector: str, link_selector: str):
        self.item_selector = item_selector
        self.title_selector = title_selector
        self.price_selector = price_selector
        self.link_selector = link_selector

    def parse(self, html: str) -> List[Listing]:
        soup = BeautifulSoup(html, "html.parser")
        listings = []
        for item in soup.select(self.item_selector):
            title_el = item.select_one(self.title_selector)
            price_el = item.select_one(self.price_selector)
            link_el = item.select_one(self.link_selector)
            listings.append(Listing(
                title=title_el.get_text(strip=True) if title_el else "",
                price=price_el.get_text(strip=True) if price_el else "",
                link=link_el.get("href", "") if link_el else "",
            ))
        return listings


class ScraperPipeline:
    """Orchestre le scraping et l'export CSV."""

    def __init__(self, url: str, scraper: ListingScraper, wait_selector: str = None):
        self.url = url
        self.scraper = scraper
        self.wait_selector = wait_selector

    def run(self, output_csv: str = "resultats.csv") -> List[Listing]:
        with SeleniumBrowser(headless=True) as driver:
            browser = SeleniumBrowser.__new__(SeleniumBrowser)
            browser.driver = driver
            html = browser.load_page(self.url, self.wait_selector)

        listings = self.scraper.parse(html)
        logger.info("%d annonces extraites", len(listings))
        self.export_csv(listings, output_csv)
        return listings

    @staticmethod
    def export_csv(listings: List[Listing], path: str):
        if not listings:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(asdict(listings[0]).keys()))
            writer.writeheader()
            for item in listings:
                writer.writerow(asdict(item))


if __name__ == "__main__":
    # Exemple: recherche de materiel informatique (a adapter au site cible)
    scraper = ListingScraper(
        item_selector=".product-card",       # selecteur de chaque annonce
        title_selector=".product-title",
        price_selector=".product-price",
        link_selector="a",
    )
    pipeline = ScraperPipeline(
        url="https://exemple-site-hardware.com/recherche?q=carte+graphique",
        scraper=scraper,
        wait_selector=".product-card",
    )
    results = pipeline.run("resultats_hardware.csv")
    for r in results[:5]:
        print(r)
