# parser.py
# Extracts investment data from BC Teachers' Pension Plan annual reports

import os
import re
import logging
import pdfplumber
import config

# Setup logging
logger = logging.getLogger(__name__)


class BCTeachersPDFParser:
    """Parses BC Teachers' annual report PDFs to extract investment portfolio data"""

    def __init__(self):
        self.logger = logger

    def extract_year_from_filename(self, file_path):
        """Extract year from filename"""
        filename = os.path.basename(file_path)
        match = re.search(r'(\d{4})', filename)
        if match:
            return match.group(1)
        return None

    def find_investment_table_page(self, pdf):
        """
        Search through PDF pages to find the INVESTMENT PORTFOLIO table.
        Returns (page_number, page_object, text) or (None, None, None) if not found.
        """

        self.logger.info("Searching for INVESTMENT PORTFOLIO table...")

        # Look for page with both "INVESTMENT PORTFOLIO" and "Total investments"
        # Use case-insensitive matching
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()

            if text:
                text_upper = text.upper()
                # Check for investment portfolio/held keywords
                has_investment_table = any(keyword.upper() in text_upper for keyword in config.PDF_TABLE_KEYWORDS)
                # Check for total investments
                has_total = 'TOTAL INVESTMENTS' in text_upper

                if has_investment_table and has_total:
                    self.logger.info(f"Found INVESTMENT PORTFOLIO table on page {page_num}")
                    return page_num, page, text

        self.logger.warning("INVESTMENT PORTFOLIO table not found in PDF")
        return None, None, None

    def parse_investment_values_from_text(self, text):
        """
        Extract investment values from the text using regex patterns.
        Returns a dictionary mapping investment categories to their values.
        """

        investments = {}

        # Pattern: category_name value (with optional $ and commas, handle negatives)
        # Example: "Short-term $ 623 1.5" -> extract 623
        # Example: "Leverage (4,142) (10.0)" -> extract -4142
        # Example: "Real estate1 6,109 16.1" -> extract 6,109 (skip the footnote "1")

        lines = text.split('\n')

        for line in lines:
            # Try to match each investment category
            for asset_key, asset_names in config.PDF_INVESTMENT_NAMES.items():
                for asset_name in asset_names:
                    # Case insensitive match
                    if asset_name.lower() in line.lower():
                        # Extract numbers from the line
                        # Pattern variations to handle different formats:
                        # 1. Numbers with commas: 6,109 or 1,751
                        # 2. Numbers with 3+ digits without commas: 831 or 623
                        # 3. Negative values in parentheses: (3,622) or (84)

                        # Check if value is in parentheses (negative)
                        if '(' in line and ')' in line:
                            # Extract value within parentheses (negative)
                            paren_match = re.search(r'\((\d{1,3}(?:,\d{3})*)\)', line)
                            if paren_match:
                                value_str = paren_match.group(1).replace(',', '')
                                investments[asset_key] = -float(value_str)
                                self.logger.debug(f"Extracted {asset_key}: -{value_str} (negative)")
                                break
                        else:
                            # Extract positive values
                            # Look for numbers with commas first (e.g., "6,109")
                            comma_match = re.search(r'\$?\s*(\d{1,3}(?:,\d{3})+)', line)
                            if comma_match:
                                value_str = comma_match.group(1).replace(',', '')
                                investments[asset_key] = float(value_str)
                                self.logger.debug(f"Extracted {asset_key}: {value_str} (comma format)")
                                break

                            # If no commas, look for numbers
                            # Priority 1: 3+ digit numbers (e.g., 623, 1214)
                            # Priority 2: 1-2 digit numbers followed by space and decimal (e.g., "8 0.0")
                            #            to avoid matching footnote markers (e.g., "real estate1")

                            # First try 3+ digits
                            digit_matches = re.findall(r'\b(\d{3,})\b', line)
                            if digit_matches:
                                # Use the first 3+ digit number found
                                value_str = digit_matches[0]
                                try:
                                    investments[asset_key] = float(value_str)
                                    self.logger.debug(f"Extracted {asset_key}: {value_str} (3+ digits)")
                                    break
                                except ValueError:
                                    continue

                            # If no 3+ digit number found, try 1-2 digit numbers followed by space+digit pattern
                            # This matches: "Cash and unsettled trades 8 0.0" but not "real estate1 6,481"
                            small_num_match = re.search(r'\b(\d{1,2})\s+\d+\.\d+', line)
                            if small_num_match:
                                value_str = small_num_match.group(1)
                                try:
                                    investments[asset_key] = float(value_str)
                                    self.logger.debug(f"Extracted {asset_key}: {value_str} (1-2 digits)")
                                    break
                                except ValueError:
                                    continue

        return investments

    def extract_table_to_text(self, pdf_path, output_dir=None):
        """
        Extract the INVESTMENT PORTFOLIO table and save to text file.
        This helps us understand the table structure before parsing values.
        Returns the path to the saved text file.
        """

        year = self.extract_year_from_filename(pdf_path)
        self.logger.info(f"Extracting table from {year} report: {pdf_path}")

        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Find the page with the investment table
                page_num, page, text = self.find_investment_table_page(pdf)

                if not page:
                    self.logger.error("Could not find INVESTMENT PORTFOLIO table")
                    return None

                # Create output directory if specified
                if output_dir:
                    os.makedirs(output_dir, exist_ok=True)
                else:
                    output_dir = os.path.dirname(pdf_path)

                # Save the raw text to file
                output_file = os.path.join(output_dir, f"investment_table_{year}.txt")

                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write("="*80 + "\n")
                    f.write(f"INVESTMENT PORTFOLIO TABLE - {year}\n")
                    f.write(f"Source: {os.path.basename(pdf_path)}\n")
                    f.write(f"Page: {page_num}\n")
                    f.write("="*80 + "\n\n")

                    # Try to extract structured table data first
                    self.logger.info("Attempting structured table extraction...")
                    tables = page.extract_tables()

                    if tables:
                        self.logger.info(f"Found {len(tables)} table(s) on page")

                        # Write structured tables
                        f.write("STRUCTURED TABLE EXTRACTION:\n")
                        f.write("-"*80 + "\n\n")

                        for i, table in enumerate(tables, 1):
                            f.write(f"Table {i}:\n")
                            f.write("-"*80 + "\n")

                            # Find the maximum width for each column
                            if table:
                                col_widths = []
                                for col_idx in range(len(table[0]) if table[0] else 0):
                                    max_width = max(
                                        len(str(row[col_idx] or '')) if col_idx < len(row) else 0
                                        for row in table
                                    )
                                    col_widths.append(max(max_width, 10))  # Minimum 10 chars

                                # Write each row with proper column alignment
                                for row in table:
                                    formatted_row = []
                                    for col_idx, cell in enumerate(row):
                                        cell_str = str(cell or '').strip()
                                        width = col_widths[col_idx]
                                        formatted_row.append(cell_str.ljust(width))
                                    f.write("  ".join(formatted_row) + "\n")

                            f.write("\n")
                    else:
                        self.logger.warning("No structured tables found, using text extraction")

                    # Also write raw text for comparison
                    f.write("\n" + "="*80 + "\n")
                    f.write("RAW TEXT EXTRACTION:\n")
                    f.write("="*80 + "\n\n")
                    f.write(text)
                    f.write("\n" + "="*80 + "\n")

                self.logger.info(f"Table saved to: {output_file}")
                return output_file

        except Exception as e:
            self.logger.error(f"Error extracting table: {e}", exc_info=True)
            return None

    def parse_pdf(self, pdf_path):
        """
        Main parsing method - extracts investment values from PDF.
        Returns dictionary with year and all investment values.
        """

        year = self.extract_year_from_filename(pdf_path)
        self.logger.info(f"Parsing {year} report: {pdf_path}")

        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Find the page with investment table
                page_num, page, text = self.find_investment_table_page(pdf)

                if not page:
                    self.logger.error("Could not find INVESTMENT PORTFOLIO table")
                    return {
                        'year': year,
                        'pdf_path': pdf_path,
                        'investments': None,
                        'status': 'failed'
                    }

                # Extract values from text
                investments = self.parse_investment_values_from_text(text)

                # Save table text for reference
                output_dir = os.path.join(os.path.dirname(pdf_path), 'extracted_tables')
                table_file = self.extract_table_to_text(pdf_path, output_dir)

                # Validate we got all required categories
                required = config.REQUIRE_ALL_CATEGORIES
                missing = []

                if required:
                    for asset_key in config.PDF_INVESTMENT_NAMES.keys():
                        if asset_key not in investments:
                            missing.append(asset_key)

                    if missing:
                        self.logger.warning(f"Missing categories: {missing}")

                self.logger.info(f"Successfully extracted {len(investments)} investment categories")

                return {
                    'year': year,
                    'pdf_path': pdf_path,
                    'investments': investments,
                    'table_file': table_file,
                    'page_num': page_num,
                    'missing_categories': missing,
                    'status': 'success' if not missing or not required else 'partial'
                }

        except Exception as e:
            self.logger.error(f"Error parsing PDF: {e}", exc_info=True)
            return {
                'year': year,
                'pdf_path': pdf_path,
                'investments': None,
                'status': 'failed'
            }


def main():
    """Test the parser"""
    import logger_setup
    logger_setup.setup_logging()

    # Find the most recent downloaded PDF
    download_base = './downloads'

    # Get the latest timestamped folder
    if os.path.exists(download_base):
        timestamped_dirs = [d for d in os.listdir(download_base)
                          if os.path.isdir(os.path.join(download_base, d)) and d != 'latest']

        if timestamped_dirs:
            latest_dir = sorted(timestamped_dirs)[-1]
            download_dir = os.path.join(download_base, latest_dir)

            # Find all PDFs
            pdf_files = []
            for root, dirs, files in os.walk(download_dir):
                for file in files:
                    if file.endswith('.pdf') and not file.endswith('.crdownload'):
                        pdf_files.append(os.path.join(root, file))

            if pdf_files:
                print(f"\nFound {len(pdf_files)} PDF(s) to parse\n")

                parser = BCTeachersPDFParser()

                for pdf_file in pdf_files:
                    print(f"\nProcessing: {os.path.basename(pdf_file)}")
                    print("="*60)
                    result = parser.parse_pdf(pdf_file)

                    if result['status'] in ['success', 'partial']:
                        print(f"  Year: {result['year']}")
                        print(f"  Page: {result['page_num']}")
                        print(f"  Status: {result['status'].upper()}")

                        if result['investments']:
                            print(f"\n  Extracted Investment Values ($ millions):")
                            print("  " + "-"*56)

                            for asset_key, value in sorted(result['investments'].items()):
                                asset_label = asset_key.replace('_', ' ').title()
                                print(f"  {asset_label:40s}: {value:>10,.0f}")

                            print("  " + "-"*56)
                            print(f"  Total categories extracted: {len(result['investments'])}")

                        if result['missing_categories']:
                            print(f"\n  [WARNING] Missing categories: {result['missing_categories']}")

                        if result['table_file']:
                            print(f"\n  Table text saved to: {result['table_file']}")

                        print("\n  [OK] Extraction successful\n")
                    else:
                        print(f"  [FAILED] Failed to extract table\n")
            else:
                print("No PDF files found in downloads folder")
        else:
            print("No timestamped folders found in downloads")
    else:
        print("Downloads folder not found")


if __name__ == '__main__':
    main()
