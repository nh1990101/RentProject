"""
按照正确规则重新匹配所有房间的抄表数据：
收租月份 -> 查找抄表日期在该月的数据
"""
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
import sqlite3

def excel_date_to_python(excel_date):
    if not excel_date:
        return None
    try:
        base_date = datetime(1899, 12, 30)
        return base_date + timedelta(days=float(excel_date))
    except:
        return None

def read_shared_strings(zip_file):
    try:
        with zip_file.open('xl/sharedStrings.xml') as f:
            tree = ET.parse(f)
            root = tree.getroot()
            strings = []
            for si in root.findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t'):
                if si.text:
                    strings.append(si.text)
            return strings
    except:
        return []

def get_cell_value(row_elem, col_letter, shared_strings):
    ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    row_num = row_elem.get('r')
    target_ref = f'{col_letter}{row_num}'

    cells = row_elem.findall('main:c', ns)
    for cell in cells:
        if cell.get('r') == target_ref:
            val_elem = cell.find('main:v', ns)
            if val_elem is not None and val_elem.text:
                cell_type = cell.get('t')
                if cell_type == 's':
                    idx = int(val_elem.text)
                    if idx < len(shared_strings):
                        return shared_strings[idx]
                else:
                    return val_elem.text
    return None

def get_room_meter_data_by_month(room_sheet):
    """
    获取房间数据，按抄表日期月份索引
    返回：{(year, month): {'water': x, 'elec': y}}
    """
    meter_by_month = {}

    with ZipFile('收租记录清单_整理后.xlsx', 'r') as zip_file:
        shared_strings = read_shared_strings(zip_file)

        with zip_file.open(f'xl/worksheets/{room_sheet}') as f:
            tree = ET.parse(f)
            root = tree.getroot()
            ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
            rows = root.findall('.//main:row', ns)

            for i in range(2, len(rows)):
                row = rows[i]
                meter_date = get_cell_value(row, 'K', shared_strings)
                water = get_cell_value(row, 'L', shared_strings)
                elec = get_cell_value(row, 'M', shared_strings)

                if meter_date and water and elec:
                    md = excel_date_to_python(meter_date)
                    if md and md.year == 2026:
                        key = (md.year, md.month)
                        meter_by_month[key] = {
                            'water': float(water),
                            'elec': float(elec),
                            'meter_date': md
                        }

    return meter_by_month

# 所有房间配置
rooms_config = {
    '101': {'sheet': 'sheet4.xml', 'payment_ids': {3: 72, 4: 73, 5: 74, 6: 75}},
    '102': {'sheet': 'sheet5.xml', 'payment_ids': {3: 449, 4: 450, 5: 451, 6: 452}},
    '201': {'sheet': 'sheet6.xml', 'payment_ids': {3: 147, 4: 148, 5: 149, 6: 150}},
    '202': {'sheet': 'sheet7.xml', 'payment_ids': {3: 222, 4: 223, 5: 224, 6: 225}},
    '301': {'sheet': 'sheet8.xml', 'payment_ids': {3: 297, 4: 298, 5: 299, 6: 300}},
    '302': {'sheet': 'sheet9.xml', 'payment_ids': {3: 374, 4: 375, 5: 376, 6: 377}},
}

print('='*100)
print('按抄表日期重新匹配所有房间数据')
print('='*100)

# 收集所有更新
updates = []

for room_num, config in rooms_config.items():
    print(f'\\nRoom {room_num}:')
    print('-'*100)

    meter_data = get_room_meter_data_by_month(config['sheet'])

    for month, payment_id in config['payment_ids'].items():
        key = (2026, month)
        if key in meter_data:
            data = meter_data[key]
            meter_date = data['meter_date'].strftime('%Y-%m-%d')
            water_val = data['water']
            elec_val = data['elec']
            print(f'  {month}月收租 -> 抄表{meter_date}: water={water_val}, elec={elec_val}')

            updates.append({
                'payment_id': payment_id,
                'reading_date': f'2026-{month:02d}-01',  # 抄表日期设为该月1号
                'water': data['water'],
                'elec': data['elec']
            })
        else:
            print(f'  {month}月收租 -> 未找到{month}月的抄表数据')

# 更新数据库
print('\\n' + '='*100)
print('开始更新数据库...')
print('='*100)

conn = sqlite3.connect('rent_manager/database/rent_manager.db')
cursor = conn.cursor()

for update in updates:
    cursor.execute('''
        UPDATE meter_readings
        SET reading_date = ?, water_reading = ?, electricity_reading = ?
        WHERE payment_id = ?
    ''', (update['reading_date'], update['water'], update['elec'], update['payment_id']))
    pid = update['payment_id']
    water_val = update['water']
    elec_val = update['elec']
    print(f'Updated payment_id {pid}: {water_val} / {elec_val}')

conn.commit()
conn.close()

print('\\n' + '='*100)
print('完成！所有房间数据已按抄表日期重新匹配')
print('='*100)
