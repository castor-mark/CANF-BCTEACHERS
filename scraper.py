# scraper.py
# Downloads Annual Report PDFs from BC Teachers' Pension Plan website

import os
import time
import logging
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import config
import concurrent.futures
import requests
import re

# Setup logging
logger = logging.getLogger(__name__)


class BCTeachersDownloader:
    """Downloads annual report PDFs from BC Teachers' Pension Plan website"""

    def __init__(self):
        self.driver = None
        self.download_dir = None
        self.logger = logger

    def setup_driver(self):
        """Initialize Chrome driver with download preferences"""

        # Create download directory with timestamp
        self.download_dir = os.path.abspath(config.DOWNLOAD_DIR)
        os.makedirs(self.download_dir, exist_ok=True)

        chrome_options = Options()

        # Set download directory
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True,  # Don't open in browser
            "plugins.plugins_disabled": ["Chrome PDF Viewer"]
        }
        chrome_options.add_experimental_option("prefs", prefs)

        if config.HEADLESS_MODE:
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--disable-gpu')

        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.set_page_load_timeout(config.WAIT_TIMEOUT)

        self.logger.info(f"Chrome driver initialized")
        self.logger.info(f"Download directory: {self.download_dir}")

    def navigate_to_annual_reports_page(self):
        """Navigate to the annual reports page"""

        self.logger.info(f"Navigating to {config.BASE_URL}")

        self.driver.get(config.BASE_URL)
        time.sleep(config.PAGE_LOAD_DELAY)

        self.logger.info("Page loaded successfully")

    def extract_year_from_text(self, text):
        """Extract year from report title (e.g., '2024 Annual Report' -> 2024)"""

        # Look for 4-digit year
        match = re.search(r'(\d{4})', text)
        if match:
            return match.group(1)
        return None

    def get_report_links(self):
        """
        Extract all report links from the annual reports page.
        Returns list of dicts with year, title, URL, and posted date.
        """

        self.logger.info("Extracting report links...")

        try:
            # Find the h4 heading "Read our most recent annual reports"
            h4_elements = self.driver.find_elements(By.TAG_NAME, 'h4')
            target_container = None

            for h4 in h4_elements:
                if 'Read our most recent annual reports' in h4.text:
                    # Found the heading, get its parent container
                    target_container = h4.find_element(By.XPATH, './ancestor::div[contains(@class, "container-fluid")]')
                    self.logger.info("Found annual reports container")
                    break

            if not target_container:
                self.logger.error("Could not find 'Read our most recent annual reports' section")
                return []

            # Find all paragraph elements that contain report links
            paragraphs = target_container.find_elements(By.TAG_NAME, 'p')

            self.logger.info(f"Found {len(paragraphs)} paragraph elements")

            reports = []

            for para in paragraphs:
                try:
                    # Try to find a link in this paragraph
                    link_elements = para.find_elements(By.TAG_NAME, 'a')

                    if not link_elements:
                        continue

                    link_element = link_elements[0]
                    url = link_element.get_attribute('href')
                    title = link_element.text.strip()

                    # Skip if no title or URL
                    if not title or not url:
                        continue

                    # Extract year from title
                    year = self.extract_year_from_text(title)

                    # Try to find the posted date (next sibling span)
                    posted_date = None
                    try:
                        date_spans = para.find_elements(By.CSS_SELECTOR, config.SELECTORS['report_date_span'])
                        if date_spans:
                            posted_date = date_spans[0].text.strip()
                    except:
                        pass

                    if year and url:
                        reports.append({
                            'year': year,
                            'title': title,
                            'url': url,
                            'posted_date': posted_date
                        })
                        self.logger.debug(f"Found: {year} - {title} - Posted: {posted_date}")

                except Exception as e:
                    self.logger.warning(f"Error extracting report from paragraph: {e}")
                    continue

            self.logger.info(f"Extracted {len(reports)} valid report links")
            return reports

        except Exception as e:
            self.logger.error(f"Error getting report links: {e}")
            return []

    def filter_reports_by_config(self, reports):
        """
        Filter reports based on TARGET_YEAR configuration.
        Returns filtered list.
        """

        # Check PROCESS_ALL_YEARS first
        if config.PROCESS_ALL_YEARS:
            self.logger.info(f"Mode: ALL YEARS - {len(reports)} reports")
            return reports

        if config.TARGET_YEAR is None:
            # Get the most recent report (first in list, assuming descending order)
            if reports:
                # Sort by year descending to get latest
                reports_sorted = sorted(reports, key=lambda x: x['year'], reverse=True)
                filtered = [reports_sorted[0]]
                self.logger.info(f"Mode: Latest year - {filtered[0]['year']}")
                return filtered
            return []
        else:
            # Specific year
            target_year_str = str(config.TARGET_YEAR)
            filtered = [r for r in reports if r['year'] == target_year_str]
            self.logger.info(f"Mode: Specific year {config.TARGET_YEAR} - {len(filtered)} report(s)")
            return filtered

    def download_pdf_direct(self, report_info):
        """
        Download PDF directly using requests (faster, parallel-safe).
        For 2024-style links that point to a page (not direct PDF),
        navigate with Selenium to trigger download.
        Returns the local file path if successful.
        """

        year = report_info['year']
        title = report_info['title']
        url = report_info['url']

        # Create year subdirectory
        year_dir = os.path.join(self.download_dir, year)
        os.makedirs(year_dir, exist_ok=True)

        # Generate filename
        filename = f"TPP_Annual_Report_{year}.pdf"
        expected_file = os.path.join(year_dir, filename)

        # Check if file already exists (caching)
        if os.path.exists(expected_file) and os.path.getsize(expected_file) > 10000:
            self.logger.info(f"Cached: {year} - {filename}")
            return expected_file

        self.logger.info(f"Downloading {year} - {title}")

        try:
            # Check if URL is a direct PDF link or a page link
            if url.endswith('.pdf'):
                # Direct PDF download with requests
                self.logger.debug(f"Direct PDF download: {url}")

                response = requests.get(url, timeout=30, stream=True)
                response.raise_for_status()

                # Save file
                with open(expected_file, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Verify file size
                if os.path.getsize(expected_file) > 10000:
                    self.logger.info(f"Downloaded: {year} - {os.path.getsize(expected_file)} bytes")
                    return expected_file
                else:
                    os.remove(expected_file)
                    self.logger.error(f"Download failed - file too small: {year}")
                    return None

            else:
                # Navigate to page and let browser auto-download the PDF
                self.logger.debug(f"Page-based download (auto-download): {url}")

                # Note: This method can't use parallel downloads because it needs the shared driver
                # Return None to indicate this needs sequential processing
                return None

        except Exception as e:
            self.logger.error(f"Download failed for {year}: {e}")
            return None

    def download_pdf_via_browser(self, report_info):
        """
        Download PDF by navigating to the page with Selenium.
        The browser auto-downloads the PDF with our configured settings.
        Returns the local file path if successful.
        """

        year = report_info['year']
        title = report_info['title']
        url = report_info['url']

        # Create year subdirectory
        year_dir = os.path.join(self.download_dir, year)
        os.makedirs(year_dir, exist_ok=True)

        # Check existing files before navigation
        initial_files = set(os.listdir(self.download_dir))
        if os.path.exists(year_dir):
            initial_files.update(os.listdir(year_dir))

        self.logger.info(f"Downloading {year} via browser navigation - {title}")

        try:
            # Navigate to the page - browser will auto-download
            self.driver.get(url)
            time.sleep(config.DOWNLOAD_WAIT_TIME)  # Wait for download to complete

            # Check for new files in both base and year directory
            final_files = set(os.listdir(self.download_dir))
            if os.path.exists(year_dir):
                final_files.update(os.listdir(year_dir))

            new_files = final_files - initial_files

            # Filter out .crdownload files (incomplete downloads)
            pdf_files = [f for f in new_files if f.endswith('.pdf') and not f.endswith('.crdownload')]

            if pdf_files:
                # Find the downloaded file
                downloaded_file = None
                for fname in pdf_files:
                    # Check both locations
                    path_base = os.path.join(self.download_dir, fname)
                    path_year = os.path.join(year_dir, fname)

                    if os.path.exists(path_base):
                        downloaded_file = path_base
                    elif os.path.exists(path_year):
                        downloaded_file = path_year

                    if downloaded_file and os.path.getsize(downloaded_file) > 10000:
                        # Move to year directory if not already there
                        if downloaded_file == path_base:
                            final_path = os.path.join(year_dir, fname)
                            os.rename(downloaded_file, final_path)
                            downloaded_file = final_path

                        self.logger.info(f"Downloaded: {year} - {os.path.getsize(downloaded_file)} bytes")
                        return downloaded_file

                self.logger.error(f"Download failed - file too small: {year}")
                return None
            else:
                self.logger.error(f"No PDF file downloaded for {year}")
                return None

        except Exception as e:
            self.logger.error(f"Browser download failed for {year}: {e}")
            return None

    def download_reports(self):
        """
        Main method to download reports based on configuration.
        Returns list of downloaded file paths and metadata.
        """

        try:
            self.setup_driver()
            self.navigate_to_annual_reports_page()

            # Get all report links
            all_reports = self.get_report_links()

            if not all_reports:
                self.logger.error("No report links found")
                return []

            # Filter based on configuration
            target_reports = self.filter_reports_by_config(all_reports)

            if not target_reports:
                self.logger.error("No reports match the specified criteria")
                return []

            print(f"\n{'='*60}")
            print(f"Downloading {len(target_reports)} report(s)")
            if config.PARALLEL_DOWNLOADS:
                print(f"Mode: PARALLEL (up to {config.MAX_WORKERS} workers)")
            else:
                print(f"Mode: SEQUENTIAL")
            print(f"{'='*60}\n")

            # Download reports
            downloaded_files = []

            if config.PARALLEL_DOWNLOADS and len(target_reports) > 1:
                # Parallel download using ThreadPoolExecutor
                self.logger.info(f"Starting parallel downloads with {config.MAX_WORKERS} workers")

                with concurrent.futures.ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
                    # Submit all download tasks
                    future_to_report = {
                        executor.submit(self.download_pdf_direct, report): report
                        for report in target_reports
                    }

                    # Process completed downloads
                    for i, future in enumerate(concurrent.futures.as_completed(future_to_report), 1):
                        report = future_to_report[future]
                        try:
                            file_path = future.result()
                            if file_path:
                                downloaded_files.append({
                                    'year': report['year'],
                                    'title': report['title'],
                                    'file_path': file_path
                                })
                                print(f"[{i}/{len(target_reports)}] {report['year']} [OK]")
                            else:
                                print(f"[{i}/{len(target_reports)}] {report['year']} [FAILED]")
                        except Exception as e:
                            self.logger.error(f"Error downloading {report['year']}: {e}")
                            print(f"[{i}/{len(target_reports)}] {report['year']} [ERROR]")

                        # Rate limiting
                        if i < len(target_reports):
                            time.sleep(config.DOWNLOAD_DELAY)

            else:
                # Sequential download
                for i, report in enumerate(target_reports, 1):
                    print(f"[{i}/{len(target_reports)}] {report['year']} - {report['title']}")

                    # Try direct download first
                    file_path = self.download_pdf_direct(report)

                    # If None returned, it's a page-based download - use browser
                    if file_path is None:
                        file_path = self.download_pdf_via_browser(report)

                    if file_path:
                        downloaded_files.append({
                            'year': report['year'],
                            'title': report['title'],
                            'file_path': file_path
                        })
                        print(f"  [OK] Downloaded\n")
                    else:
                        print(f"  [FAILED]\n")

                    time.sleep(config.DOWNLOAD_DELAY)

            print(f"\n{'='*60}")
            print(f"Download complete: {len(downloaded_files)} of {len(target_reports)} successful")
            print(f"{'='*60}\n")

            return downloaded_files

        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("Browser closed")


def main():
    """Test the downloader"""
    import logger_setup
    logger_setup.setup_logging()

    downloader = BCTeachersDownloader()
    results = downloader.download_reports()

    print("\nDownloaded files:")
    for result in results:
        print(f"  {result['year']}: {result['file_path']}")


if __name__ == '__main__':
    main()
