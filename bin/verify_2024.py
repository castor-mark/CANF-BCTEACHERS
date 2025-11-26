import xlrd

wb = xlrd.open_workbook('./output/20251126_055947/20251126_055947/CANF_BCTEACHERS_DATA_20251126.xls')
sheet = wb.sheet_by_index(0)

print('=' * 80)
print('2024 EXTRACTED VALUES FROM DATA FILE')
print('=' * 80)

headers = [sheet.cell_value(1, col) for col in range(sheet.ncols)]
values = [sheet.cell_value(2, col) for col in range(sheet.ncols)]

print(f'Year: {int(values[0])}')
print()
print('Investment Values:')
print('-' * 60)

for i in range(1, len(headers)):
    val = values[i]
    if val == '':
        val_str = 'EMPTY'
    elif isinstance(val, (int, float)):
        val_str = f'{val:,.0f}'
    else:
        val_str = str(val)
    print(f'  {headers[i]:30s}: {val_str:>15s}')

print('=' * 80)
