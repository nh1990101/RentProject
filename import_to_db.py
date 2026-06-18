"""
完整导入数据到收租管理系统数据库
直接操作数据库，避免API调用
"""
import sys
import io
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
import os
import sqlite3

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 数据库路径
DB_PATH = "rent_manager/database/rent_manager.db"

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

def read_room_sheet(zip_file, shared_strings, room_name):
    """读取单个房间的收租记录"""
    sheet_file = get_sheet_file(zip_file, room_name)
    if not sheet_file:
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
print("开始导入数据到收租管理系统")
print("="*60)

# 检查数据库文件
if not os.path.exists(DB_PATH):
    print(f"错误: 数据库文件不存在: {DB_PATH}")
    sys.exit(1)

# 连接数据库
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# 读取Excel文件
with ZipFile(EXCEL_FILE, 'r') as zip_file:
    shared_strings = read_shared_strings(zip_file)
    print(f"\n✓ 读取到 {len(shared_strings)} 个共享字符串")

    # 读取租户信息
    print("\n正在读取租户信息...")
    tenants_data = read_tenant_info(zip_file, shared_strings)
    print(f"✓ 找到 {len(tenants_data)} 个租户")

    # 定义房间列表
    rooms = [
        {'room_number': '101房', 'room_type': '一房一厅', 'rent': 800, 'deposit': 800},
        {'room_number': '201房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
        {'room_number': '202房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
        {'room_number': '301房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
        {'room_number': '302房', 'room_type': '两房一厅', 'rent': 850, 'deposit': 1700},
    ]

    print("\n"+"="*60)
    print("步骤1: 导入房间数据")
    print("="*60)

    room_id_map = {}
    for room in rooms:
        cursor.execute("""
            INSERT INTO rooms (room_number, room_type, rent, deposit, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'rented', datetime('now'), datetime('now'))
        """, (room['room_number'], room['room_type'], room['rent'], room['deposit']))

        room_id = cursor.lastrowid
        room_id_map[room['room_number']] = room_id
        print(f"  ✓ {room['room_number']} (ID: {room_id})")

    conn.commit()
    print(f"\n✓ 成功导入 {len(rooms)} 个房间")

    print("\n"+"="*60)
    print("步骤2: 导入租客数据")
    print("="*60)

    tenant_id_map = {}
    for room_num, tenant in tenants_data.items():
        # 跳过非房间的记录
        if room_num not in room_id_map:
            continue

        cursor.execute("""
            INSERT INTO tenants (name, phone, id_card, address, created_at, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
        """, (tenant['name'], tenant['phone'], tenant['id_card'], tenant['address']))

        tenant_id = cursor.lastrowid
        tenant_id_map[room_num] = tenant_id
        print(f"  ✓ {tenant['name']} - {room_num} (ID: {tenant_id})")

    conn.commit()
    print(f"\n✓ 成功导入 {len(tenant_id_map)} 个租客")

    print("\n"+"="*60)
    print("步骤3: 创建租赁关系")
    print("="*60)

    rental_id_map = {}
    for room_num in room_id_map.keys():
        if room_num in tenant_id_map:
            room_id = room_id_map[room_num]
            tenant_id = tenant_id_map[room_num]

            cursor.execute("""
                INSERT INTO rentals (tenant_id, room_id, start_date, is_active, created_at)
                VALUES (?, ?, date('2020-04-01'), 1, datetime('now'))
            """, (tenant_id, room_id))

            rental_id = cursor.lastrowid
            rental_id_map[room_num] = rental_id
            print(f"  ✓ {room_num} - 租赁ID: {rental_id}")

    conn.commit()
    print(f"\n✓ 成功创建 {len(rental_id_map)} 个租赁关系")

    print("\n"+"="*60)
    print("步骤4: 导入收租记录和抄表数据")
    print("="*60)

    total_payments = 0
    total_readings = 0

    for room in rooms:
        room_name = room['room_number']
        print(f"\n正在导入 {room_name} 的记录...")

        payments = read_room_sheet(zip_file, shared_strings, room_name)

        if room_name not in rental_id_map:
            print(f"  跳过（无租赁关系）")
            continue

        rental_id = rental_id_map[room_name]

        for payment in payments:
            if not payment['payment_date']:
                continue

            # 插入收租记录
            cursor.execute("""
                INSERT INTO payments (
                    rental_id, payment_date, rent_amount, network_fee, garbage_fee,
                    water_fee, electricity_fee, other_fee, total_amount, status,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, datetime('now'), datetime('now'))
            """, (
                rental_id,
                payment['payment_date'].date(),
                payment['rent_amount'],
                payment['network_fee'],
                payment['garbage_fee'],
                payment['water_fee'],
                payment['electricity_fee'],
                payment['total_amount'],
                payment['status']
            ))

            payment_id = cursor.lastrowid
            total_payments += 1

            # 插入抄表记录
            if payment['meter_date'] and (payment['water_reading'] > 0 or payment['electricity_reading'] > 0):
                cursor.execute("""
                    INSERT INTO meter_readings (
                        payment_id, reading_date, water_reading, electricity_reading,
                        water_usage, electricity_usage, created_at
                    )
                    VALUES (?, ?, ?, ?, 0, 0, datetime('now'))
                """, (
                    payment_id,
                    payment['meter_date'].date(),
                    payment['water_reading'],
                    payment['electricity_reading']
                ))
                total_readings += 1

        print(f"  ✓ 导入 {len(payments)} 条记录")

    conn.commit()
    print(f"\n✓ 成功导入 {total_payments} 条收租记录")
    print(f"✓ 成功导入 {total_readings} 条抄表记录")

conn.close()

print("\n"+"="*60)
print("数据导入完成！")
print("="*60)
print(f"\n统计:")
print(f"  - 房间: {len(rooms)} 个")
print(f"  - 租客: {len(tenant_id_map)} 个")
print(f"  - 租赁关系: {len(rental_id_map)} 个")
print(f"  - 收租记录: {total_payments} 条")
print(f"  - 抄表记录: {total_readings} 条")
print(f"\n现在可以访问 http://localhost:5000 查看数据！")
