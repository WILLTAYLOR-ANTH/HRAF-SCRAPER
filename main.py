import csv
from typing import Any
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# =========================
# CONFIG
# =========================

URL = "https://ehrafworldcultures.yale.edu/search?q=subjects%3A(%22polygamy%22+OR+%22household%22+OR+%22marriage%22)"
OUTPUT_FILE = "example.csv"
WAIT = 30

driver = webdriver.Chrome()
wait = WebDriverWait(driver, WAIT)

# =========================
# HELPERS
# =========================

def wait_for_any_results():
    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "button.mdc-button")
        )
    )

def is_list_view():
    return len(driver.find_elements(By.CSS_SELECTOR, "section.sre-result")) > 0

def force_list_view():
    if is_list_view():
        return
    try:
        # Find and click the "View As" button
        view_as_btn = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(., 'View') and contains(., 'As')]")
            )
        )
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", view_as_btn)  # type: ignore[no-untyped-call]
        view_as_btn.click()
        
        # Wait for menu to appear and click List option
        list_item = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//li[@role='menuitem']//span[text()='List']")
            )
        )
        list_item.click()
        
        # Wait for list view to load
        wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "section.sre-result"))
        )
    except Exception as e:
        print(f"Warning: Could not switch to list view: {e}")

def expand_all_cards():
    for card in driver.find_elements(By.CSS_SELECTOR, "section.sre-result"):
        try:
            if card.get_attribute("aria-expanded") == "false":  # type: ignore[no-untyped-call]
                driver.execute_script(  # type: ignore[no-untyped-call]
                    "arguments[0].scrollIntoView({block:'center'});", card
                )
                card.click()
                wait.until(
                    lambda d: card.get_attribute("aria-expanded") == "true"  # type: ignore[no-untyped-call]
                )
        except Exception:
            continue

def next_page_exists():
    btn = driver.find_element(By.XPATH, "//button[@aria-label='Next Page']")
    return btn.is_enabled()

def go_to_next_page():
    try:
        first_result = driver.find_elements(
            By.CSS_SELECTOR, "section.sre-result"
        )[0]

        next_btn = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[@aria-label='Next Page']")
            )
        )

        driver.execute_script(  # type: ignore[no-untyped-call]
            "arguments[0].scrollIntoView({block:'center'});", next_btn
        )
        next_btn.click()

        wait.until(EC.staleness_of(first_result))
        wait_for_any_results()
        force_list_view()

        return True

    except TimeoutException:
        return False

# =========================
# EXTRACTION
# =========================

def extract_structured(writer: Any) -> None:
    cards = driver.find_elements(By.CSS_SELECTOR, "section.sre-result")

    for card in cards:
        try:
            # --- Culture block ---
            culture_name = card.find_element(
                By.CSS_SELECTOR, "h2 span"
            ).text.strip()

            culture_code = card.find_element(
                By.CSS_SELECTOR, ".sre-result__avatar"
            ).text.strip()

            # Parse region/subsistence from the complex nested structure
            summary_element = card.find_element(
                By.CSS_SELECTOR, ".sre-result__summary--regions"
            )
            
            # Get innerHTML to parse the structure
            inner_html = summary_element.get_attribute("innerHTML")  # type: ignore[no-untyped-call]
            
            # Extract continent: direct text before first <span>
            continent = ""
            region = ""
            subsistence = ""
            
            if inner_html:
                # Remove any leftover HTML tags from continent
                import re
                # Find continent (text before first span)
                first_span_idx = inner_html.find("<span>")
                if first_span_idx > 0:
                    continent_text = inner_html[:first_span_idx].strip()
                    continent = re.sub(r'<[^>]+>', '', continent_text).strip()
                
                # Find region: text inside first <span>...</span> after the icon
                span_match = re.search(r'<span>.*?keyboard_arrow_right.*?</i></small>(.*?)</span>', inner_html, re.DOTALL)
                if span_match:
                    region = span_match.group(1).strip()
                
                # Find subsistence: text after <span class="bull">
                bull_match = re.search(r'<span class="bull">.*?</span>\s*(.*?)(?:<|$)', inner_html, re.DOTALL)
                if bull_match:
                    subsistence = bull_match.group(1).strip()
                    # Remove any trailing HTML
                    subsistence = re.sub(r'<.*$', '', subsistence).strip()

            # --- Bibliographic ---
            meta = card.find_element(
                By.CSS_SELECTOR, ".title-pub-date-section"
            ).text

            lines = meta.split("\n")
            document_title = lines[0].strip()
            section_title = lines[1].replace("Section:", "").strip()

            author = card.find_element(
                By.CSS_SELECTOR, ".author-list"
            ).text.replace("By:", "").strip()

            page_number = card.find_element(
                By.XPATH, ".//span[contains(@title,'Page')]"
            ).text.replace("Page:", "").strip()

            published_year = card.find_element(
                By.XPATH, ".//span[contains(@title,'year')]"
            ).text.replace("Published:", "").strip()

            # --- OCMs ---
            ocm_codes: list[str] = []
            ocm_labels: list[str] = []

            for ocm in card.find_elements(By.CSS_SELECTOR, "a.ocm"):
                code = ocm.find_element(By.TAG_NAME, "span").text.strip()
                label = ocm.text.replace(code, "").strip()
                ocm_codes.append(code)
                ocm_labels.append(label)

            # --- Paragraph ---
            paragraph_text = card.find_element(
                By.CSS_SELECTOR, "div.sre-result__sre-content"
            ).text.strip()

            writer.writerow([  # type: ignore[no-untyped-call]
                culture_name,
                culture_code,
                continent,
                region,
                subsistence,
                document_title,
                section_title,
                author,
                published_year,
                page_number,
                "|".join(ocm_codes),
                "|".join(ocm_labels),
                paragraph_text
            ])

        except Exception:
            continue

# =========================
# MAIN
# =========================

driver.get(URL)
wait_for_any_results()
force_list_view()
force_list_view()

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "culture_name",
        "culture_code",
        "continent",
        "region",
        "subsistence",
        "document_title",
        "section_title",
        "author",
        "published_year",
        "page_number",
        "ocm_codes",
        "ocm_labels",
        "paragraph_text"
    ])

    page = 1
    while True:
        print(f"Scraping page {page}")
        expand_all_cards()
        extract_structured(writer)

        if not next_page_exists():
            break

        if not go_to_next_page():
            break

        page += 1

driver.quit()
print("SCRAPING COMPLETE")
