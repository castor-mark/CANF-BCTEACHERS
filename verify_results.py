# verify_results.py
# Compare generated DATA file with manual reference

import xlrd
from openpyxl import load_workbook

# Read manual reference file (xlsx)
wb_manual = load_workbook('./Project information/CANF_BCTEACHERS_DATA_20240829.xlsx')
ws_manual = wb_manual.active

# Read generated DATA file (xls)
wb_gen = xlrd.open_workbook('./output/20251125_143711/20251125_143711/CANF_BCTEACHERS_DATA_20251125.xls')
ws_gen = wb_gen.sheet_by_index(0)

print('='*80)
print('VERIFICATION: Generated vs Manual Reference (2024 Data)')
print('='*80)
print()

# Manual file: Row 3 has 2024 data (1-indexed in openpyxl)
# Generated file: Row 2 has 2024 data (0-indexed in xlrd)
manual_row = 3
gen_row = 2

print(f'Manual file 2024 row: {manual_row}')
print(f'Generated file 2024 row: {gen_row}')
print()
print('Comparing all categories (columns 2-16):')
print('-'*80)

differences = []
all_match = True

for col in range(1, 16):  # xlrd columns 1-15 (0-indexed)
    # Get category name from generated file
    cat_name = ws_gen.cell_value(1, col)

    # Get values (openpyxl is 1-indexed, so col+1)
    manual_val = ws_manual.cell(manual_row, col + 1).value
    gen_val = ws_gen.cell_value(gen_row, col)

    # Handle None/empty values
    if manual_val is None:
        manual_val = ''
    if gen_val == '':
        gen_val = ''

    # Compare
    if manual_val == '' and gen_val == '':
        match = True
        status = 'MATCH (both empty)'
    elif manual_val == '' or gen_val == '':
        match = False
        status = 'MISMATCH (one empty)'
        differences.append((cat_name, manual_val, gen_val))
    else:
        # Compare numeric values
        manual_float = float(manual_val)
        gen_float = float(gen_val)
        match = abs(manual_float - gen_float) < 0.01
        status = 'MATCH' if match else 'MISMATCH'

        if not match:
            differences.append((cat_name, manual_float, gen_float))

    all_match = all_match and match

    # Print
    m_str = str(manual_val) if manual_val != '' else 'EMPTY'
    g_str = str(gen_val) if gen_val != '' else 'EMPTY'

    print(f'{col:2d}. {cat_name[:30]:30s} | M: {m_str:>8s} | G: {g_str:>8s} | {status}')

print('-'*80)
print()

if differences:
    print('DIFFERENCES FOUND:')
    print('='*80)
    for cat, manual, gen in differences:
        print(f'Category: {cat}')
        print(f'  Manual:    {manual}')
        print(f'  Generated: {gen}')
        if manual != '' and gen != '':
            diff = abs(float(manual) - float(gen))
            print(f'  Diff:      {diff}')
        print()
else:
    print('ALL VALUES MATCH PERFECTLY!')
    print()

print('='*80)
print(f'RESULT: {"100% ACCURACY" if all_match else "DIFFERENCES DETECTED"}')
print('='*80)
