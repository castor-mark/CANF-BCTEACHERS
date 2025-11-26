"""
Comprehensive test of smart parser on ALL years (2020-2024)
Ensures the smart parser works for all table structures before integration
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
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_num - 1]
        image = page.to_image(resolution=300)
        pil_image = image.original

    custom_config = r'--oem 3 --psm 6'
    ocr_text = pytesseract.image_to_string(pil_image, config=custom_config)
    return ocr_text

def is_total_line(line):
    """Check if a line is a total line (just numbers, no keywords)"""
    line = line.strip()
    if not line:
        return False
    if re.match(r'^\d{1,3}(?:,\d{3})*\s+\d+', line):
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

def smart_parse_investments(text, year):
    """Smart parser that handles both flat and hierarchical structures"""
    investments = {}
    lines = text.split('\n')

    # Special mappings for subcategories to main categories
    subcategory_map = {
        'money market': 'SHORTTERMINVESTMENTS',
    }

    # Subcategory keywords to skip (don't match as main categories)
    subcategory_keywords = [
        'government bonds',
        'canadian bonds universe',
        'leverage bond fund',
        'corporate bond fund',
        'principal credit',
        'indexed',
        'active',
        'global indexed',
        'global active',
        'money market',
        'bonds (1-5 years)'
    ]

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        if not line:
            i += 1
            continue

        # Check for subcategory matches first
        for subcat_name, asset_key in subcategory_map.items():
            if subcat_name.lower() in line.lower() and asset_key not in investments:
                value, value_type = extract_value_from_line(line)
                if value is not None:
                    investments[asset_key] = value
                    break

        # Check for main category keyword matches
        for asset_key, asset_names in config.PDF_INVESTMENT_NAMES.items():
            if asset_key in investments:
                continue

            for asset_name in asset_names:
                is_subcategory = any(subcat.lower() in line.lower() for subcat in subcategory_keywords)

                if asset_name.lower() in line.lower() and not is_subcategory:
                    # Try to extract value from current line first
                    value, value_type = extract_value_from_line(line)

                    if value is not None:
                        investments[asset_key] = value
                        break
                    else:
                        # Look ahead for total line
                        for j in range(i + 1, min(i + 6, len(lines))):
                            next_line = lines[j].strip()

                            if not next_line:
                                continue

                            if is_total_line(next_line):
                                value, value_type = extract_value_from_line(next_line)
                                if value is not None:
                                    investments[asset_key] = value
                                    break

                            # Check if we hit another category keyword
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
                                break
                        break

        i += 1

    return investments

def test_year(year, pdf_path, page_num, expected_values):
    """Test extraction for a specific year"""
    print("\n" + "="*80)
    print(f"TESTING {year}")
    print("="*80)

    # Extract with OCR
    ocr_text = extract_table_with_ocr(pdf_path, page_num)

    # Parse
    investments = smart_parse_investments(ocr_text, year)

    # Compare
    correct = 0
    wrong = 0
    missing = 0

    for key in sorted(expected_values.keys()):
        expected = expected_values[key]
        actual = investments.get(key)

        if actual is None:
            missing += 1
        elif actual == expected:
            correct += 1
        else:
            wrong += 1
            print(f"  [X] {key}: Expected {expected}, Got {actual}")

    total = len(expected_values)
    accuracy = (correct / total) * 100

    print(f"\nResults: {correct}/{total} correct ({accuracy:.1f}%)")

    if accuracy == 100.0:
        print(f"[OK] {year}: PERFECT!")
        return True
    else:
        print(f"[X] {year}: FAILED - {wrong} wrong, {missing} missing")
        return False

def main():
    test_dir = r"C:\Users\Mark Castro\Documents\CANF-BCTEACHERS\test_download"

    print("="*80)
    print("COMPREHENSIVE TEST: ALL YEARS (2020-2024)")
    print("="*80)

    # Define test cases
    tests = [
        {
            'year': 2024,
            'pdf': os.path.join(test_dir, '(PDF) 2024 Annual report.pdf'),
            'page': 39,
            'expected': {
                'SHORTTERMINVESTMENTS': 623,
                'LEVERAGE': -4142,
                'BONDS': 10621,
                'CREDIT': 6584,
                'MORTGAGES': 1854,
                'DOMESTICEQUITIES': 1214,
                'DEVELOPEDEQUITIES': 4376,
                'EMEQUITIES': 1144,
                'REALESTATE': 6481,
                'PRIVATEEQUITY': 6663,
                'INFRASTRUCTURE': 5651,
                'CENTRCURMANAGE': 256,
                'CASH': 8,
                'TOTAL': 41333
            }
        },
        {
            'year': 2023,
            'pdf': os.path.join(test_dir, '(PDF) 2023 Annual report.pdf'),
            'page': 20,
            'expected': {
                'SHORTTERMINVESTMENTS': 770,
                'LEVERAGE': -3740,
                'BONDS': 9746,
                'CREDIT': 5435,
                'MORTGAGES': 1643,
                'DOMESTICEQUITIES': 1391,
                'DEVELOPEDEQUITIES': 4515,
                'EMEQUITIES': 1266,
                'REALESTATE': 6109,
                'PRIVATEEQUITY': 5959,
                'INFRASTRUCTURE': 4849,
                'CENTRCURMANAGE': -84,
                'CASH': 47,
                'TOTAL': 37906
            }
        },
        {
            'year': 2022,
            'pdf': os.path.join(test_dir, '(PDF) 2022 Annual report.pdf'),
            'page': 15,
            'expected': {
                'SHORTTERMINVESTMENTS': 831,
                'LEVERAGE': -3622,
                'BONDS': 8366,
                'CREDIT': 4281,
                'MORTGAGES': 1225,
                'DOMESTICEQUITIES': 1007,
                'DEVELOPEDEQUITIES': 5689,
                'EMEQUITIES': 1751,
                'REALESTATE': 6463,
                'PRIVATEEQUITY': 5460,
                'INFRASTRUCTURE': 4231,
                'CENTRCURMANAGE': 214,
                'CASH': 1,
                'TOTAL': 35897
            }
        },
        {
            'year': 2021,
            'pdf': os.path.join(test_dir, '(PDF) 2021 Annual report.pdf'),
            'page': 15,
            'expected': {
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
        },
        {
            'year': 2020,
            'pdf': os.path.join(test_dir, '(PDF) 2020 Annual report.pdf'),
            'page': 12,
            'expected': {
                'SHORTTERMINVESTMENTS': 743,
                'BONDS': 6271,
                'MORTGAGES': 1145,
                'DOMESTICEQUITIES': 1381,
                'DEVELOPEDEQUITIES': 7296,
                'EMEQUITIES': 2723,
                'REALESTATE': 5005,
                'PRIVATEEQUITY': 4570,
                'INFRASTRUCTURE': 3915,
                'OTHER': 1222,
                'TOTAL': 34271
            }
        }
    ]

    # Run tests
    results = []
    for test in tests:
        success = test_year(test['year'], test['pdf'], test['page'], test['expected'])
        results.append((test['year'], success))

    # Summary
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)

    all_passed = True
    for year, success in results:
        status = "[OK] PASS" if success else "[X] FAIL"
        print(f"  {status} - {year}")
        if not success:
            all_passed = False

    print("\n" + "="*80)
    if all_passed:
        print("ALL TESTS PASSED - SAFE TO INTEGRATE!")
    else:
        print("SOME TESTS FAILED - DO NOT INTEGRATE YET!")
    print("="*80)

if __name__ == "__main__":
    main()
