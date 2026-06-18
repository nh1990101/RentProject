"""
从Excel文件按月导入支出数据到数据库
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
    workbook = z.read('xl/workbook.xml')
    root = ET.fromstring(workbook)
    ns_main = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

    sheets = root.findall('.//main:sheet', ns_main)

    sheet_rid = None
    for sheet in sheets:
        if sheet.get('name') == sheet_name:
            sheet_rid = sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
            break

    if not sheet_rid:
        return []

    rels = z.read('xl/_rels/workbook.xml.rels')
    rels_root = ET.fromstring(rels)

    sheet_file = None
    for rel in rels_root.findall('.//{http://schemas.openxmlformats.org/package/2006/relationships}Relationship'):
        if rel.get('Id') == sheet_rid:
            sheet_file = 'xl/' + rel.get('Target')
            break

    if not sheet_file:
        return []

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
                if cell_type == 's':
                    idx = int(v.text)
                    if idx < len(strings):
                        value = strings[idx]
                    else:
                        value = v.text
                else:
                    value = v.text
            else:
                value = ''

            col_letter = ''.join(c for c in cell_ref if c.isalpha())
            row_cells[col_letter] = value

        rows_data.append((row_num, row_cells))

    return rows_data

def parse_monthly_expenses_from_sheet(sheet_name, rows):
    """从汇总表解析按月支出数据"""
    import re
    match = re.search(r'(\d{4})', sheet_name)
    if not match:
        print(f"警告: 无法从'{sheet_name}'提取年份")
        return []

    year = int(match.group(1))

    # 支出类别列映射
    expense_columns = {
        'I': '水费',
        'J': '电费',
        'K': '税费',
        'L': '维修',
        'M': '车位费',
        'N': '清洁费',
        'O': '其他'
    }

    expenses = []

    # 第5-16行应该是1-12月的数据
    for row_num, cells in rows:
        if 5 <= row_num <= 16:
            month_str = cells.get('B', '').strip()

            # 提取月份数字
            month_match = re.search(r'(\d+)', month_str)
            if not month_match:
                continue

            month = int(month_match.group(1))

            # 解析每个支出类别
            for col, category in expense_columns.items():
                value_str = cells.get(col, '').strip()
                if value_str:
                    try:
                        amount = float(value_str)
                        if amount > 0:
                            # 记录到每月最后一天
                            if month == 12:
                                expense_date = datetime(year, 12, 31).date()
                            else:
                                import calendar
                                last_day = calendar.monthrange(year, month)[1]
                                expense_date = datetime(year, month, last_day).date()

                            expenses.append({
                                'expense_date': expense_date,
                                'year': year,
                                'month': month,
                                'category': category,
                                'amount': amount,
                                'description': f'{year}年{month}月{category}',
                                'remark': f'从{sheet_name}按月导入'
                            })
                    except (ValueError, TypeError):
                        continue

    return expenses

def import_monthly_expenses():
    """从Excel按月导入支出数据"""
    excel_file = '收租记录清单 2026.5.2.xlsx'

    with zipfile.ZipFile(excel_file, 'r') as z:
        # 获取所有汇总表
        workbook = z.read('xl/workbook.xml')
        root = ET.fromstring(workbook)
        ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

        sheets = root.findall('.//main:sheet', ns)
        summary_sheets = [s.get('name') for s in sheets if '汇总' in s.get('name', '')]

        print(f'找到汇总表: {summary_sheets}\n')

        all_expenses = []

        for sheet_name in summary_sheets:
            print(f'处理工作表: {sheet_name}')
            rows = get_sheet_data(z, sheet_name)
            expenses = parse_monthly_expenses_from_sheet(sheet_name, rows)

            if expenses:
                print(f'  找到 {len(expenses)} 条按月支出记录')
                all_expenses.extend(expenses)
            else:
                print(f'  未找到支出记录')

        # 导入到数据库
        if all_expenses:
            print(f'\n开始导入 {len(all_expenses)} 条支出记录到数据库...')

            with app.app_context():
                # 先删除之前导入的年度汇总数据（remark包含"汇总"）
                old_summary = Expense.query.filter(Expense.remark.like('%汇总%')).all()
                for exp in old_summary:
                    db.session.delete(exp)
                print(f'  删除旧的年度汇总数据: {len(old_summary)} 条')

                imported = 0
                skipped = 0

                for exp_data in all_expenses:
                    # 检查是否已存在相同的记录
                    existing = Expense.query.filter_by(
                        year=exp_data['year'],
                        month=exp_data['month'],
                        category=exp_data['category']
                    ).filter(Expense.remark.like('%按月导入%')).first()

                    if existing:
                        # 更新金额
                        existing.amount = exp_data['amount']
                        existing.expense_date = exp_data['expense_date']
                        print(f"更新: {exp_data['year']}-{exp_data['month']:02d} {exp_data['category']} = {exp_data['amount']:.2f}")
                        skipped += 1
                        continue

                    expense = Expense(**exp_data)
                    db.session.add(expense)
                    imported += 1

                db.session.commit()

                print(f'\n导入完成!')
                print(f'  新增: {imported} 条')
                print(f'  更新: {skipped} 条')

                # 验证
                total = Expense.query.count()
                print(f'  数据库中总计: {total} 条支出记录')

                # 显示2026年5月的支出
                print(f'\n2026年5月支出明细:')
                may_expenses = Expense.query.filter_by(year=2026, month=5).all()
                may_total = sum(e.amount for e in may_expenses)
                for exp in may_expenses:
                    print(f'  {exp.category}: {exp.amount:.2f} 元')
                print(f'  总计: {may_total:.2f} 元')
        else:
            print('\n未找到任何支出数据')

if __name__ == '__main__':
    import_monthly_expenses()
