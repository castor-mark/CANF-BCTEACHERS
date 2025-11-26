"""
Test parser for 2021 Annual Report
Extracts the investment table structure using keyword search like the main parser
"""

import pdfplumber
import re
import os
import sys

# Add parent directory to path to import config
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import config

def find_investment_table_page(pdf):
    """
    Search for the page containing the investment table using keywords.
    Same approach as parser.py
    """
    keywords = [
        'INVESTMENT PORTFOLIO',
        'INVESTMENTS HELD',
        'SHORT-TERM',
        'LEVERAGE',
        'BONDS',
        'CREDIT',
        'MORTGAGES'
    ]

    for page_num, page in enumerate(pdf.pages, 1):
        text = page.extract_text()
        if text:
            text_upper = text.upper()
            # Check if multiple keywords are present
            keyword_matches = sum(1 for keyword in keywords if keyword in text_upper)
            if keyword_matches >= 4:  # At least 4 keywords found
                print(f"[OK] Found investment table on page {page_num} ({keyword_matches} keywords matched)")
                return page_num, page, text

    return None, None, None

def parse_investment_values_from_text(text):
    """
    Parse investment values from text using the same logic as parser.py
    This is copied from parser.py to test what values get extracted
    """
    investments = {}

    lines = text.split('\n')

    for line in lines:
        # Try to match each investment category
        for asset_key, asset_names in config.PDF_INVESTMENT_NAMES.items():
            for asset_name in asset_names:
                # Case insensitive match
                if asset_name.lower() in line.lower():
                    # Check if value is in parentheses (negative)
                    if '(' in line and ')' in line:
                        # Extract value within parentheses (negative)
                        paren_match = re.search(r'\((\d{1,3}(?:,\d{3})*)\)', line)
                        if paren_match:
                            value_str = paren_match.group(1).replace(',', '')
                            investments[asset_key] = -float(value_str)
                            print(f"  [{asset_key}] = -{value_str} (negative) from line: {line.strip()}")
                            break
                    else:
                        # Extract positive values
                        # Look for numbers with commas first (e.g., "6,109")
                        comma_match = re.search(r'\$?\s*(\d{1,3}(?:,\d{3})+)', line)
                        if comma_match:
                            value_str = comma_match.group(1).replace(',', '')
                            investments[asset_key] = float(value_str)
                            print(f"  [{asset_key}] = {value_str} (comma format) from line: {line.strip()}")
                            break

                        # First try 3+ digits
                        digit_matches = re.findall(r'\b(\d{3,})\b', line)
                        if digit_matches:
                            # Use the first 3+ digit number found
                            value_str = digit_matches[0]
                            try:
                                investments[asset_key] = float(value_str)
                                print(f"  [{asset_key}] = {value_str} (3+ digits) from line: {line.strip()}")
                                break
                            except ValueError:
                                continue

                        # If no 3+ digit number found, try 1-2 digit numbers followed by space+digit pattern
                        small_num_match = re.search(r'\b(\d{1,2})\s+\d+\.\d+', line)
                        if small_num_match:
                            value_str = small_num_match.group(1)
                            try:
                                investments[asset_key] = float(value_str)
                                print(f"  [{asset_key}] = {value_str} (1-2 digits) from line: {line.strip()}")
                                break
                            except ValueError:
                                continue

    return investments

def extract_2021_table(pdf_path):
    """Extract the investment table from 2021 report"""

    print("="*80)
    print("EXTRACTING 2021 INVESTMENT TABLE STRUCTURE")
    print("="*80)
    print(f"PDF: {pdf_path}\n")

    with pdfplumber.open(pdf_path) as pdf:
        # Extract specifically page 15 (INVESTMENTS HELD table)
        page_num = 15
        page = pdf.pages[page_num - 1]  # 0-indexed
        text = page.extract_text()

        print(f"[OK] Extracting page {page_num} (INVESTMENTS HELD table)")

        print("\n" + "-"*80)
        print("RAW TEXT EXTRACTION:")
        print("-"*80)
        print(text)
        print("\n")

        # Parse investment values using the same logic as parser.py
        print("-"*80)
        print("PARSING INVESTMENT VALUES (using parser.py logic):")
        print("-"*80)
        investments = parse_investment_values_from_text(text)

        print("\n" + "-"*80)
        print("EXTRACTED VALUES SUMMARY:")
        print("-"*80)
        for key, value in investments.items():
            print(f"  {key}: {value}")
        print(f"\nTotal categories extracted: {len(investments)}/15")

        # Check for missing categories
        expected_categories = set(config.PDF_INVESTMENT_NAMES.keys()) - {'OTHER', 'TOTAL'}
        extracted_categories = set(investments.keys()) - {'OTHER', 'TOTAL'}
        missing = expected_categories - extracted_categories
        if missing:
            print(f"Missing categories: {sorted(missing)}")
        print("\n")

        # Try structured table extraction
        print("-"*80)
        print("STRUCTURED TABLE EXTRACTION:")
        print("-"*80)

        tables = page.extract_tables()
        print(f"Found {len(tables)} table(s) on page\n")

        for i, table in enumerate(tables, 1):
            print(f"\n--- Table {i} ---")
            for row in table:
                if row and any(cell for cell in row if cell):  # Skip empty rows
                    print(row)

        # Save to file
        base_dir = os.path.dirname(pdf_path)
        output_file = os.path.join(base_dir, 'extracted_2021_table.txt')

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write(f"2021 INVESTMENT TABLE - PAGE {page_num}\n")
            f.write("="*80 + "\n\n")
            f.write("RAW TEXT:\n")
            f.write("-"*80 + "\n")
            f.write(text)
            f.write("\n\n")
            f.write("="*80 + "\n")
            f.write(f"STRUCTURED TABLES ({len(tables)} found)\n")
            f.write("="*80 + "\n\n")
            for i, table in enumerate(tables, 1):
                f.write(f"\n--- Table {i} ---\n")
                for row in table:
                    if row and any(cell for cell in row if cell):
                        f.write(str(row) + "\n")

        print(f"\n\n[OK] Table saved to: {output_file}")
        return text, tables

if __name__ == "__main__":
    pdf_path = r"C:\Users\Mark Castro\Documents\CANF-BCTEACHERS\test_download\(PDF) 2021 Annual report.pdf"

    text, tables = extract_2021_table(pdf_path)

    print("\n")
    print("="*80)
    print("EXTRACTION COMPLETE")
    print("="*80)
