"""
Smart parser for 2021 Annual Report with hierarchical table structure
Handles cases where:
1. Keyword is on one line, value is on the next line
2. Keyword line has subcategories, and total is on a separate line
"""

import pdfplumber
import pytesseract
from PIL import Image
import re
import os
import sys

# Add parent directory to path to import config
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import config

# Set Tesseract path for Windows
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_table_with_ocr(pdf_path, page_num):
    """Extract table from specific page using Tesseract OCR"""
    print(f"\n[OK] Converting page {page_num} to image using pdfplumber...")

    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_num - 1]
        image = page.to_image(resolution=300)
        pil_image = image.original

    print(f"[OK] Running Tesseract OCR on page {page_num}...")
    custom_config = r'--oem 3 --psm 6'
    ocr_text = pytesseract.image_to_string(pil_image, config=custom_config)

    return ocr_text

def is_total_line(line):
    """
    Check if a line is a total line (just numbers, no keywords)
    Examples:
    - "9,540 25.3"
    - "4,239 11 2"
    - "1,165 3 1"
    """
    # Remove whitespace
    line = line.strip()
    if not line:
        return False

    # Check if line starts with a number (possibly with comma)
    # Total lines typically start with the dollar amount
    if re.match(r'^\d{1,3}(?:,\d{3})*\s+\d+', line):
        # Make sure it doesn't contain alphabetic keywords
        # (to distinguish from lines like "Mortgages 1,064 2.8")
        if not re.search(r'[a-zA-Z]', line):
            return True

    return False

def extract_value_from_line(line):
    """Extract the first significant value from a line"""
    # Try negative values in parentheses first
    paren_match = re.search(r'\((\d{1,3}(?:,\d{3})*)\)', line)
    if paren_match:
        value_str = paren_match.group(1).replace(',', '')
        return -float(value_str), 'negative'

    # Try comma format
    comma_match = re.search(r'\$?\s*(\d{1,3}(?:,\d{3})+)', line)
    if comma_match:
        value_str = comma_match.group(1).replace(',', '')
        return float(value_str), 'comma'

    # Try 3+ digits
    digit_matches = re.findall(r'\b(\d{3,})\b', line)
    if digit_matches:
        return float(digit_matches[0]), '3+digits'

    # Try 1-2 digits followed by space and digit
    small_num_match = re.search(r'\b(\d{1,2})\s+\d+', line)
    if small_num_match:
        return float(small_num_match.group(1)), '1-2digits'

    return None, None

def smart_parse_investments(text):
    """
    Smart parser that handles hierarchical structure:
    - Tracks when we find a keyword
    - Looks ahead for values on same line or next lines
    - Identifies total lines (numbers only)
    - Handles special cases like "Money market" under "Short-term"
    """
    investments = {}
    lines = text.split('\n')

    print("\n" + "="*80)
    print("SMART PARSING (Hierarchical Structure)")
    print("="*80)

    # Special mappings for subcategories to main categories
    subcategory_map = {
        'money market': 'SHORTTERMINVESTMENTS',
    }

    # Subcategory keywords to skip (don't match as main categories)
    subcategory_keywords = [
        'government bonds',
        'leverage bond fund',
        'corporate bond fund',
        'principal credit',
        'indexed',
        'active',
        'global indexed',
        'global active',
        'money market'
    ]

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        if not line:
            i += 1
            continue

        # Check for subcategory matches first (these take precedence)
        for subcat_name, asset_key in subcategory_map.items():
            if subcat_name.lower() in line.lower() and asset_key not in investments:
                value, value_type = extract_value_from_line(line)
                if value is not None:
                    investments[asset_key] = value
                    print(f"\n[{asset_key}] = {value} ({value_type})")
                    print(f"  From subcategory line: {line}")
                    break

        # Check for main category keyword matches
        for asset_key, asset_names in config.PDF_INVESTMENT_NAMES.items():
            # Skip if already extracted
            if asset_key in investments:
                continue

            for asset_name in asset_names:
                # Skip if this line is a subcategory (e.g., "Government bonds" shouldn't match "Bonds")
                is_subcategory = any(subcat.lower() in line.lower() for subcat in subcategory_keywords)

                if asset_name.lower() in line.lower() and not is_subcategory:
                    print(f"\n>>> Found keyword '{asset_name}' for {asset_key}")
                    print(f"    Line {i}: {line}")

                    # Try to extract value from current line first
                    value, value_type = extract_value_from_line(line)

                    if value is not None:
                        # Value found on same line
                        investments[asset_key] = value
                        print(f"    -> EXTRACTED: [{asset_key}] = {value} ({value_type}) [same line]")
                        break
                    else:
                        # No value on current line, look ahead for total line
                        print(f"    -> No value on keyword line, looking ahead...")

                        # Look ahead up to 5 lines for a total line
                        for j in range(i + 1, min(i + 6, len(lines))):
                            next_line = lines[j].strip()

                            if not next_line:
                                continue

                            print(f"       Checking line {j}: {next_line}")

                            # Check if this is a total line (just numbers)
                            if is_total_line(next_line):
                                value, value_type = extract_value_from_line(next_line)
                                if value is not None:
                                    investments[asset_key] = value
                                    print(f"    -> EXTRACTED: [{asset_key}] = {value} ({value_type}) [total line]")
                                    break

                            # Check if we hit another main category keyword (stop looking)
                            # But only if it's NOT a subcategory line
                            is_next_subcategory = any(subcat.lower() in next_line.lower() for subcat in subcategory_keywords)

                            found_other_keyword = False
                            if not is_next_subcategory:
                                for other_key, other_names in config.PDF_INVESTMENT_NAMES.items():
                                    if other_key == asset_key:
                                        continue
                                    for other_name in other_names:
                                        if other_name.lower() in next_line.lower():
                                            found_other_keyword = True
                                            break
                                    if found_other_keyword:
                                        break

                            if found_other_keyword:
                                print(f"       -> Hit another category keyword, stopping search")
                                break

                        # If still not found, mark as not extracted
                        if asset_key not in investments:
                            print(f"    -> NOT FOUND")

                        break

        i += 1

    return investments

def main():
    pdf_path = r"C:\Users\Mark Castro\Documents\CANF-BCTEACHERS\test_download\(PDF) 2021 Annual report.pdf"
    page_num = 15

    print("="*80)
    print("SMART PARSER TEST FOR 2021 REPORT")
    print("="*80)
    print(f"PDF: {pdf_path}")
    print(f"Page: {page_num}\n")

    # Extract text using OCR
    ocr_text = extract_table_with_ocr(pdf_path, page_num)

    # Save OCR output
    output_file = os.path.join(os.path.dirname(pdf_path), 'smart_parser_ocr_output.txt')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("OCR TEXT OUTPUT\n")
        f.write("="*80 + "\n\n")
        f.write(ocr_text)

    print(f"\n[OK] OCR output saved to: {output_file}")

    # Parse with smart parser
    investments = smart_parse_investments(ocr_text)

    print("\n" + "="*80)
    print("FINAL EXTRACTED VALUES:")
    print("="*80)
    expected_values = {
        'SHORTTERMINVESTMENTS': 851,
        'LEVERAGE': -3658,
        'BONDS': 9540,
        'CREDIT': 4239,
        'MORTGAGES': 1064,
        'DOMESTICEQUITIES': 1165,
        'DEVELOPEDEQUITIES': 7038,
        'EMEQUITIES': 2048,
        'REALESTATE': 5995,
        'PRIVATEEQUITY': 5385,
        'INFRASTRUCTURE': 3911,
        'CENTRCURMANAGE': 10,
        'CASH': 130,
        'TOTAL': 37718
    }

    correct = 0
    wrong = 0
    missing = 0

    for key in sorted(expected_values.keys()):
        expected = expected_values[key]
        actual = investments.get(key)

        if actual is None:
            status = "MISSING"
            missing += 1
            symbol = "[X]"
        elif actual == expected:
            status = "CORRECT"
            correct += 1
            symbol = "[OK]"
        else:
            status = f"WRONG (expected {expected})"
            wrong += 1
            symbol = "[X]"

        print(f"  {symbol} {key:20s}: {actual if actual else 'N/A':10} {status}")

    print("\n" + "="*80)
    print(f"RESULTS: {correct} correct, {wrong} wrong, {missing} missing out of {len(expected_values)}")
    accuracy = (correct / len(expected_values)) * 100
    print(f"ACCURACY: {accuracy:.1f}%")
    print("="*80)

if __name__ == "__main__":
    main()
