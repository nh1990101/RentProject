"""
从Excel文件导入支出数据到数据库
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'rent_manager'))

import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from app import app, db
from models import Expense

def get_shared_strings(z):
    """获取共享字符串表"""
    try:
        shared_strings_xml = z.read('xl/sharedStrings.xml')
        root = ET.fromstring(shared_strings_xml)
        ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        strings = []
        for si in root.findall('.//main:si', ns):
            t = si.find('.//main:t', ns)
            if t is not None and t.text:
                strings.append(t.text)
            else:
                strings.append('')
        return strings
    except:
        return []

def get_sheet_data(z, sheet_name):
    """读取指定sheet的数据"""
    # 先找到sheet对应的文件
    workbook = z.read('xl/workbook.xml')
    root = ET.fromstring(workbook)
    ns_main = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    ns_r = {'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

    sheets = root.findall('.//main:sheet', ns_main)

    sheet_rid = None
    for sheet in sheets:
        if sheet.get('name') == sheet_name:
            sheet_rid = sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
            break

    if not sheet_rid:
        return []

    # 读取关系文件找到对应的xml
    rels = z.read('xl/_rels/workbook.xml.rels')
    rels_root = ET.fromstring(rels)

    sheet_file = None
    for rel in rels_root.findall('.//{http://schemas.openxmlformats.org/package/2006/relationships}Relationship'):
        if rel.get('Id') == sheet_rid:
            sheet_file = 'xl/' + rel.get('Target')
            break

    if not sheet_file:
        return []

    # 读取sheet数据
    sheet_xml = z.read(sheet_file)
    sheet_root = ET.fromstring(sheet_xml)

    strings = get_shared_strings(z)

    rows_data = []
    for row in sheet_root.findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'):
        row_num = int(row.get('r', 0))
        row_cells = {}

        for cell in row.findall('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c'):
            cell_ref = cell.get('r', '')
            cell_type = cell.get('t', '')

            v = cell.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v')
            if v is not None and v.text:
                if cell_type == 's':  # shared string
                    idx = int(v.text)
                    if idx < len(strings):
                        value = strings[idx]
                    else:
                        value = v.text
                else:
                    value = v.text
            else:
                value = ''

            # 提取列号
            col_letter = ''.join(c for c in cell_ref if c.isalpha())
            row_cells[col_letter] = value

        rows_data.append((row_num, row_cells))

    return rows_data

def parse_expenses_from_sheet(sheet_name, rows):
    """从汇总表解析支出数据"""
    # 从sheet名称提取年份
    year = None
    import re
    match = re.search(r'(\d{4})', sheet_name)
    if match:
        year = int(match.group(1))
    else:
        print(f"警告: 无法从'{sheet_name}'提取年份")
        return []

    expenses = []

    # 找到支出部分
    # 根据观察，在第21行有"序号 项目 金额"标题
    # 第22行开始是数据，到"累计"行结束
    in_expense_section = False

    for row_num, cells in rows:
        col_b = cells.get('B', '').strip()
        col_c = cells.get('C', '').strip()
        col_d = cells.get('D', '').strip()

        # 找到"序号 项目 金额"标题行（使用 in 判断更宽松）
        if ('序' in col_b or '号' in col_b) and '项目' in col_c:
            in_expense_section = True
            print(f"  找到支出数据起始行: {row_num}")
            continue

        # 如果遇到"累计"，结束支出部分
        if '累计' in col_b:
            print(f"  支出数据结束行: {row_num}")
            break

        # 解析支出记录
        if in_expense_section and col_c and col_d:
            category = col_c.strip()
            try:
                amount = float(col_d)
                if amount > 0:
                    # 对于年度汇总，我们把支出记录到该年的12月31日
                    expense_date = datetime(year, 12, 31).date()

                    expenses.append({
                        'expense_date': expense_date,
                        'year': year,
                        'month': 12,  # 年度汇总记录到12月
                        'category': category,
                        'amount': amount,
                        'description': f'{year}年度{category}汇总',
                        'remark': f'从{sheet_name}导入'
                    })
                    print(f"    找到: {category} = {amount}")
            except (ValueError, TypeError) as e:
                print(f"    跳过无效行 {row_num}: {col_c} = {col_d} (错误: {e})")
                continue

    return expenses

def import_expenses_from_excel():
    """从Excel导入支出数据"""
    excel_file = '收租记录清单 2026.5.2.xlsx'

    with zipfile.ZipFile(excel_file, 'r') as z:
        # 获取所有汇总表
        workbook = z.read('xl/workbook.xml')
        root = ET.fromstring(workbook)
        ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

        sheets = root.findall('.//main:sheet', ns)
        summary_sheets = [s.get('name') for s in sheets if '汇总' in s.get('name', '')]

        print(f'找到汇总表: {summary_sheets}')

        all_expenses = []

        for sheet_name in summary_sheets:
            print(f'\n处理工作表: {sheet_name}')
            rows = get_sheet_data(z, sheet_name)
            expenses = parse_expenses_from_sheet(sheet_name, rows)

            if expenses:
                print(f'  找到 {len(expenses)} 条支出记录')
                for exp in expenses:
                    print(f"    - {exp['category']}: {exp['amount']:.2f}")
                all_expenses.extend(expenses)
            else:
                print(f'  未找到支出记录')

        # 导入到数据库
        if all_expenses:
            print(f'\n开始导入 {len(all_expenses)} 条支出记录到数据库...')

            with app.app_context():
                imported = 0
                skipped = 0

                for exp_data in all_expenses:
                    # 检查是否已存在
                    existing = Expense.query.filter_by(
                        year=exp_data['year'],
                        month=exp_data['month'],
                        category=exp_data['category']
                    ).first()

                    if existing:
                        print(f"跳过: {exp_data['year']}-{exp_data['month']} {exp_data['category']} (已存在)")
                        skipped += 1
                        continue

                    expense = Expense(**exp_data)
                    db.session.add(expense)
                    imported += 1

                db.session.commit()

                print(f'\n导入完成!')
                print(f'  成功导入: {imported} 条')
                print(f'  跳过重复: {skipped} 条')

                # 验证
                total = Expense.query.count()
                print(f'  数据库中总计: {total} 条支出记录')
        else:
            print('\n未找到任何支出数据')

if __name__ == '__main__':
    import_expenses_from_excel()
