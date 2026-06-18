"""
从Excel导入数据到收租管理系统
"""
import sys
import io
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import requests
from datetime import datetime, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# API基础URL
BASE_URL = "http://localhost:5000"

# Excel文件路径
EXCEL_FILE = "收租记录清单_整理后.xlsx"

# XML命名空间
NS = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def excel_date_to_python(excel_date):
    """将Excel日期数字转换为Python日期"""
    if not excel_date or excel_date == '':
        return None
    try:
        base_date = datetime(1899, 12, 30)
        return base_date + timedelta(days=float(excel_date))
    except:
        return None

def read_shared_strings(zip_file):
    """读取共享字符串表"""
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
    """获取单元格值"""
    row_num = row_elem.get('r')
    target_ref = f'{col_letter}{row_num}'

    cells = row_elem.findall('main:c', NS)
    for cell in cells:
        if cell.get('r') == target_ref:
            val_elem = cell.find('main:v', NS)
            if val_elem is not None and val_elem.text:
                cell_type = cell.get('t')
                if cell_type == 's':  # 共享字符串
                    idx = int(val_elem.text)
                    if idx < len(shared_strings):
                        return shared_strings[idx]
                else:
                    return val_elem.text
    return None

def get_sheet_file(zip_file, sheet_name):
    """获取工作表文件路径"""
    with zip_file.open('xl/workbook.xml') as f:
        tree = ET.parse(f)
        root = tree.getroot()
        sheets = root.findall('.//main:sheet', NS)

        for sheet in sheets:
            if sheet.get('name') == sheet_name:
                sheet_id = sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
                break
        else:
            return None

    with zip_file.open('xl/_rels/workbook.xml.rels') as f:
        tree = ET.parse(f)
        root = tree.getroot()
        for rel in root:
            if rel.get('Id') == sheet_id:
                return 'xl/' + rel.get('Target')
    return None

def read_tenant_info(zip_file, shared_strings):
    """读取租户信息工作表"""
    sheet_file = get_sheet_file(zip_file, '租户信息')
    if not sheet_file:
        return {}

    with zip_file.open(sheet_file) as f:
        tree = ET.parse(f)
        root = tree.getroot()
        rows = root.findall('.//main:row', NS)

        tenants = {}
        for row in rows:
            row_num = int(row.get('r'))
            if row_num < 3:  # 跳过标题行
                continue

            room = get_cell_value(row, 'A', shared_strings)
            name = get_cell_value(row, 'B', shared_strings)
            phone = get_cell_value(row, 'C', shared_strings)
            id_card = get_cell_value(row, 'D', shared_strings)
            address = get_cell_value(row, 'E', shared_strings)

            if room and name:
                tenants[room] = {
                    'name': name,
                    'phone': phone or '',
                    'id_card': id_card or '',
                    'address': address or ''
                }

        return tenants

def read_fee_standards(zip_file, shared_strings):
    """读取收费标准"""
    sheet_file = get_sheet_file(zip_file, '收费标准')
    if not sheet_file:
        return {}

    with zip_file.open(sheet_file) as f:
        tree = ET.parse(f)
        root = tree.getroot()
        rows = root.findall('.//main:row', NS)

        # 简单提取最新的标准
        return {
            'network_fee': 60,
            'garbage_fee': 10,
            'water_unit_price': 4,
            'electricity_unit_price': 1
        }

def read_room_sheet(zip_file, shared_strings, room_name):
    """读取单个房间的收租记录"""
    sheet_file = get_sheet_file(zip_file, room_name)
    if not sheet_file:
        print(f"  未找到工作表: {room_name}")
        return []

    with zip_file.open(sheet_file) as f:
        tree = ET.parse(f)
        root = tree.getroot()
        rows = root.findall('.//main:row', NS)

        payments = []
        for row in rows:
            row_num = int(row.get('r'))
            if row_num < 3:  # 跳过标题行
                continue

            # 读取数据
            tenant_name = get_cell_value(row, 'A', shared_strings)
            payment_date = get_cell_value(row, 'B', shared_strings)
            rent = get_cell_value(row, 'C', shared_strings)
            network_fee = get_cell_value(row, 'D', shared_strings)
            garbage_fee = get_cell_value(row, 'E', shared_strings)
            water_fee = get_cell_value(row, 'F', shared_strings)
            elec_fee = get_cell_value(row, 'G', shared_strings)
            total = get_cell_value(row, 'H', shared_strings)
            status = get_cell_value(row, 'I', shared_strings)
            meter_date = get_cell_value(row, 'K', shared_strings)
            water_reading = get_cell_value(row, 'L', shared_strings)
            elec_reading = get_cell_value(row, 'M', shared_strings)

            # 必须有收租日期
            if not payment_date:
                continue

            payment_data = {
                'tenant_name': tenant_name,
                'payment_date': excel_date_to_python(payment_date),
                'rent_amount': float(rent) if rent else 0,
                'network_fee': float(network_fee) if network_fee else 0,
                'garbage_fee': float(garbage_fee) if garbage_fee else 0,
                'water_fee': float(water_fee) if water_fee else 0,
                'electricity_fee': float(elec_fee) if elec_fee else 0,
                'total_amount': float(total) if total else 0,
                'status': 'paid' if status == '已收' else 'pending',
                'meter_date': excel_date_to_python(meter_date),
                'water_reading': float(water_reading) if water_reading else 0,
                'electricity_reading': float(elec_reading) if elec_reading else 0
            }

            payments.append(payment_data)

        return payments

print("="*60)
print("开始从Excel导入数据到收租管理系统")
print("="*60)

# 读取Excel文件
with ZipFile(EXCEL_FILE, 'r') as zip_file:
    shared_strings = read_shared_strings(zip_file)
    print(f"\n读取到 {len(shared_strings)} 个共享字符串")

    # 读取租户信息
    print("\n正在读取租户信息...")
    tenants_data = read_tenant_info(zip_file, shared_strings)
    print(f"找到 {len(tenants_data)} 个租户")

    # 读取收费标准
    fee_standards = read_fee_standards(zip_file, shared_strings)

    # 定义房间列表
    rooms = [
        {'room_number': '101房', 'room_type': '一房一厅', 'rent': 800, 'deposit': 800},
        {'room_number': '102房', 'room_type': '一房一厅', 'rent': 450, 'deposit': 900},
        {'room_number': '201房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
        {'room_number': '202房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
        {'room_number': '301房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
        {'room_number': '302房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
    ]

    print("\n"+"="*60)
    print("开始导入房间和租客数据...")
    print("="*60)

    # 这里先输出提取到的数据，后续可以通过API导入
    print("\n房间列表:")
    for room in rooms:
        print(f"  - {room['room_number']}: {room['room_type']}, 租金¥{room['rent']}, 押金¥{room['deposit']}")

    print("\n租户列表:")
    for room_num, tenant in tenants_data.items():
        print(f"  - {room_num}: {tenant['name']} ({tenant['phone']})")

    print("\n各房间收租记录数量:")
    for room in rooms:
        room_name = room['room_number']
        payments = read_room_sheet(zip_file, shared_strings, room_name)
        print(f"  - {room_name}: {len(payments)} 条记录")

        # 显示前3条记录作为样例
        if payments:
            print(f"    样例记录:")
            for i, p in enumerate(payments[:3]):
                if p['payment_date']:
                    print(f"      {i+1}. {p['payment_date'].strftime('%Y-%m-%d')}: 租金¥{p['rent_amount']}, 水电费¥{p['water_fee']+p['electricity_fee']}")

print("\n"+"="*60)
print("数据提取完成！")
print("="*60)
