"""
Test OCR extraction for 2021 Annual Report
Uses pdfplumber to find the table page, then Tesseract OCR for extraction
"""

import pdfplumber
import pytesseract
from PIL import Image
import re
import os
import sys
import io

# Add parent directory to path to import config
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import config

# Set Tesseract path for Windows
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def find_investment_table_page(pdf):
    """
    Search for the page containing the investment table using keywords.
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
            keyword_matches = sum(1 for keyword in keywords if keyword in text_upper)
            if keyword_matches >= 4:
                print(f"[OK] Found investment table on page {page_num} ({keyword_matches} keywords matched)")
                return page_num

    return None

def extract_table_with_ocr(pdf_path, page_num):
    """
    Extract table from specific page using Tesseract OCR
    Uses pdfplumber to convert page to image
    """
    print(f"\n[OK] Converting page {page_num} to image using pdfplumber...")

    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_num - 1]  # 0-indexed

        # Convert page to PIL Image
        image = page.to_image(resolution=300)
        pil_image = image.original

    print(f"[OK] Running Tesseract OCR on page {page_num}...")

    # Use pytesseract to extract text with table structure
    # psm 6 = Assume a single uniform block of text
    # psm 4 = Assume a single column of text of variable sizes
    custom_config = r'--oem 3 --psm 6'

    ocr_text = pytesseract.image_to_string(pil_image, config=custom_config)

    return ocr_text

def parse_investment_values_from_text(text):
    """
    Parse investment values from OCR text using the same logic as parser.py
    """
    investments = {}
    lines = text.split('\n')

    print("\n" + "="*80)
    print("LINE-BY-LINE PARSING:")
    print("="*80)

    for line in lines:
        if not line.strip():
            continue

        # Try to match each investment category
        for asset_key, asset_names in config.PDF_INVESTMENT_NAMES.items():
            # Skip if already found (prevent overwriting)
            if asset_key in investments:
                continue

            for asset_name in asset_names:
                # Case insensitive match
                if asset_name.lower() in line.lower():
                    print(f"\nChecking line: {line.strip()}")
                    print(f"  Matched keyword: {asset_name} -> {asset_key}")

                    # Check if value is in parentheses (negative)
                    if '(' in line and ')' in line:
                        paren_match = re.search(r'\((\d{1,3}(?:,\d{3})*)\)', line)
                        if paren_match:
                            value_str = paren_match.group(1).replace(',', '')
                            investments[asset_key] = -float(value_str)
                            print(f"  -> EXTRACTED: [{asset_key}] = -{value_str} (negative)")
                            break
                    else:
                        # Extract positive values
                        comma_match = re.search(r'\$?\s*(\d{1,3}(?:,\d{3})+)', line)
                        if comma_match:
                            value_str = comma_match.group(1).replace(',', '')
                            investments[asset_key] = float(value_str)
                            print(f"  -> EXTRACTED: [{asset_key}] = {value_str} (comma format)")
                            break

                        # Try 3+ digits
                        digit_matches = re.findall(r'\b(\d{3,})\b', line)
                        if digit_matches:
                            value_str = digit_matches[0]
                            investments[asset_key] = float(value_str)
                            print(f"  -> EXTRACTED: [{asset_key}] = {value_str} (3+ digits)")
                            break

                        # Try 1-2 digit numbers followed by space+digit pattern
                        small_num_match = re.search(r'\b(\d{1,2})\s+\d+', line)
                        if small_num_match:
                            value_str = small_num_match.group(1)
                            investments[asset_key] = float(value_str)
                            print(f"  -> EXTRACTED: [{asset_key}] = {value_str} (1-2 digits)")
                            break

    return investments

def main():
    pdf_path = r"C:\Users\Mark Castro\Documents\CANF-BCTEACHERS\test_download\(PDF) 2021 Annual report.pdf"

    print("="*80)
    print("TESTING OCR EXTRACTION FOR 2021 REPORT")
    print("="*80)
    print(f"PDF: {pdf_path}\n")

    # Step 1: Find the page with investment table using pdfplumber
    print("Step 1: Finding investment table page with pdfplumber...")
    with pdfplumber.open(pdf_path) as pdf:
        page_num = find_investment_table_page(pdf)

    if not page_num:
        print("ERROR: Investment table page not found")
        return

    # For 2021, we know it's page 15
    page_num = 15
    print(f"Using page {page_num} (INVESTMENTS HELD)")

    # Step 2: Extract text using OCR
    ocr_text = extract_table_with_ocr(pdf_path, page_num)

    if not ocr_text:
        return

    # Save OCR output
    output_file = os.path.join(os.path.dirname(pdf_path), 'ocr_2021_output.txt')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("OCR TEXT OUTPUT\n")
        f.write("="*80 + "\n\n")
        f.write(ocr_text)

    print(f"\n[OK] OCR output saved to: {output_file}")

    print("\n" + "="*80)
    print("OCR TEXT:")
    print("="*80)
    print(ocr_text)

    # Step 3: Parse investment values
    print("\n" + "="*80)
    print("PARSING INVESTMENT VALUES FROM OCR:")
    print("="*80)
    investments = parse_investment_values_from_text(ocr_text)

    print("\n" + "="*80)
    print("EXTRACTED VALUES SUMMARY:")
    print("="*80)
    for key, value in sorted(investments.items()):
        print(f"  {key}: {value}")
    print(f"\nTotal categories extracted: {len(investments)}/15")

    # Check for missing categories
    expected_categories = set(config.PDF_INVESTMENT_NAMES.keys()) - {'OTHER', 'TOTAL'}
    extracted_categories = set(investments.keys()) - {'OTHER', 'TOTAL'}
    missing = expected_categories - extracted_categories
    if missing:
        print(f"\nMissing categories: {sorted(missing)}")

    print("\n" + "="*80)
    print("OCR EXTRACTION COMPLETE")
    print("="*80)

if __name__ == "__main__":
    main()
