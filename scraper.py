"""
Google Maps Web Scraper using Selenium
Searches for business types in specified locations and exports to CSV
"""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import csv
import random


class GoogleMapsScraper:
    def __init__(self, output_file='google_maps_businesses.csv'):
        """Initialize the Firefox WebDriver"""
        options = webdriver.FirefoxOptions()
        # Uncomment the line below to run in headless mode (no browser window)
        options.add_argument('--headless')

        self.driver = webdriver.Firefox(options=options)
        self.driver.maximize_window()
        self.wait = WebDriverWait(self.driver, 10)
        self.output_file = output_file
        self.all_businesses = []

        # Initialize CSV file with headers
        self._initialize_csv()
        self.seen_keys = set()

    def _initialize_csv(self):
        """Create CSV file with headers"""
        with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['name', 'address', 'phone', 'website']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
        print(f"Initialized output file: {self.output_file}")

    def _business_key(self, data):
        # Use name + address as a simple surrogate key
        return data["name"].strip().lower(), data["address"].strip().lower()

    def _add_if_new(self, data):
        key = self._business_key(data)
        if key in self.seen_keys:
            return False
        self.seen_keys.add(key)
        return True

    def _append_to_csv(self, business_data):
        """
        Append a single business to the CSV file immediately

        Args:
            business_data: Dictionary containing business information
        """
        with open(self.output_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = ['name', 'address', 'phone', 'website']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writerow(business_data)

    def search_google_maps(self, search_term, location):
        """
        Search Google Maps for a specific term in a location

        Args:
            search_term: Business type (e.g., "plumber")
            location: State or city (e.g., "Illinois")
        """
        query = f"{search_term} in {location}"
        url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"

        print(f"\nSearching for: {query}")
        self.driver.get(url)

        # Wait for results to load
        time.sleep(random.uniform(3, 5))

    def scroll_results(self, max_scrolls=5):
        """
        Scroll through the results panel to load more businesses

        Args:
            max_scrolls: Maximum number of times to scroll
        """
        try:
            # Find the scrollable results panel
            scrollable_div = self.driver.find_element(By.CSS_SELECTOR,
                                                      "div[role='feed']")

            for i in range(max_scrolls):
                # Scroll to bottom of the results panel
                self.driver.execute_script(
                    'arguments[0].scrollTo(0, arguments[0].scrollHeight);',
                    scrollable_div
                )
                time.sleep(random.uniform(2, 3))
                print(f"Scrolled {i + 1}/{max_scrolls} times")

        except NoSuchElementException:
            print("Could not find results panel to scroll")

    def extract_business_data(self):
        """
        Extract business information from the current search results
        Saves each business to CSV immediately after extraction

        Returns:
            Number of businesses extracted
        """
        count = 0

        try:
            # Wait for results to be present
            self.wait.until(EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div[role='feed']")
            ))

            # Find all business listings
            results = self.driver.find_elements(By.CSS_SELECTOR,
                                                "div[role='feed'] > div > div > a")

            print(f"Found {len(results)} business listings")

            for idx, result in enumerate(results):
                try:
                    # Click on the business to open details panel
                    self.driver.execute_script("arguments[0].click();", result)
                    time.sleep(random.uniform(1.5, 2.5))

                    business_data = self.extract_details()

                    if business_data["name"] != "Not Available":
                        if self._add_if_new(business_data):
                            self._append_to_csv(business_data)
                            self.all_businesses.append(business_data)
                            count += 1
                        else:
                            print(f"Duplicate skipped: {business_data['name']}")
                        print(f"Extracted and saved: {business_data['name']}")

                except KeyboardInterrupt:
                    print(f"\nInterrupted during extraction. Saved {count} businesses so far.")
                    raise
                except Exception as e:
                    print(f"Error extracting business {idx + 1}: {str(e)}")
                    continue

        except TimeoutException:
            print("Timeout waiting for results to load")
        except KeyboardInterrupt:
            raise

        return count

    def extract_details(self):
        """
        Extract details from the currently opened business panel

        Returns:
            Dictionary with business name, address, phone, and website
        """
        data = {
            'name': 'Not Available',
            'address': 'Not Available',
            'phone': 'Not Available',
            'website': 'Not Available',
        }

        try:
            # Extract business name
            try:
                name = self.driver.find_element(By.CSS_SELECTOR,
                                                "h1.DUwDvf").text
                data['name'] = name
            except NoSuchElementException:
                pass

            # Extract address
            try:
                address = self.driver.find_element(By.CSS_SELECTOR,
                                                   "button[data-item-id='address'] div.rogA2c").text
                data['address'] = address
            except NoSuchElementException:
                pass

            # Extract phone number
            try:
                phone = self.driver.find_element(By.CSS_SELECTOR,
                                                 "button[data-item-id*='phone'] div.rogA2c").text
                data['phone'] = phone
            except NoSuchElementException:
                pass

            # Extract website
            try:
                website_element = self.driver.find_element(By.CSS_SELECTOR,
                                                           "a[data-item-id='authority']")
                website = website_element.get_attribute('href')
                data['website'] = website
            except NoSuchElementException:
                pass
            # Note: Email is typically not available on Google Maps listings
            # It would require visiting the business website

        except Exception as e:
            print(f"Error extracting details: {str(e)}")

        return data

    def get_total_count(self):
        """Return total number of businesses collected"""
        return len(self.all_businesses)

    def close(self):
        """Close the browser"""
        self.driver.quit()


def main():
    # Configuration
    search_terms = [
        "plumber",
        "electrician",
        "hvac",
        "roofer"
    ]

    location = "Illinois"
    max_scrolls = 5  # Number of times to scroll for more results
    today = time.strftime("%Y-%m-%d")
    output_file = f"google_maps_businesses_{today}.csv"

    # Initialize scraper
    scraper = GoogleMapsScraper(output_file)

    try:
        for term in search_terms:
            # Search for the term
            scraper.search_google_maps(term, location)

            # Scroll to load more results
            scraper.scroll_results(max_scrolls)

            # Extract business data (saves automatically)
            count = scraper.extract_business_data()

            print(f"\nExtracted {count} businesses for '{term}'")
            print(f"Total businesses collected: {scraper.get_total_count()}")

            # Delay between different search terms
            time.sleep(random.uniform(3, 5))

        print(f"\nScraping complete!")
        print(f"Total businesses collected: {scraper.get_total_count()}")
        print(f"Data saved to: {output_file}")

    except KeyboardInterrupt:
        print(f"\n\nScraping interrupted by user")
        print(f"Businesses saved before interruption: {scraper.get_total_count()}")
        print(f"Data saved to: {output_file}")

    except Exception as e:
        print(f"\nError during scraping: {str(e)}")
        print(f"Businesses saved before error: {scraper.get_total_count()}")

    finally:
        scraper.close()


if __name__ == "__main__":
    main()