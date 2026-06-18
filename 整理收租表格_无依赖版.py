#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
收租表格整理脚本 - 无需openpyxl版本
直接操作Excel的XML文件来修改数据
"""

import sys
import io
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import os
import shutil
from datetime import datetime

# 设置UTF-8输出
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 配置
INPUT_FILE = "收租记录清单 2026.5.2.xlsx"
OUTPUT_FILE = "收租记录清单_整理后.xlsx"
ROOM_SHEETS = ["101房", "102房", "201房", "202房", "301房", "302房"]

# 列索引（从0开始）- 对应Excel的列
# A=0, B=1, C=2, ... K=10, L=11, M=12
COL_TENANT = 0      # A列: 租客姓名
COL_RENT_DATE = 1   # B列: 收租日期
COL_RENT = 2        # C列: 租金
COL_METER_DATE = 10 # K列: 抄表日期
COL_WATER_METER = 11 # L列: 水表读数
COL_ELEC_METER = 12  # M列: 电表读数

# XML命名空间
NS = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

# 注册命名空间以避免输出时添加ns0前缀
ET.register_namespace('', 'http://schemas.openxmlformats.org/spreadsheetml/2006/main')
ET.register_namespace('r', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships')

def col_num_to_letter(col_num):
    """将列索引转换为Excel列字母"""
    result = ""
    while col_num >= 0:
        result = chr(col_num % 26 + 65) + result
        col_num = col_num // 26 - 1
    return result

def get_cell_ref(row, col):
    """生成单元格引用，如A1, B2等"""
    return f"{col_num_to_letter(col)}{row}"

def get_cell_value(row_elem, col_index):
    """从行元素中获取指定列的值"""
    target_ref = get_cell_ref(int(row_elem.get('r')), col_index)
    cells = row_elem.findall('main:c', NS)
    for cell in cells:
        if cell.get('r') == target_ref:
            val_elem = cell.find('main:v', NS)
            if val_elem is not None and val_elem.text:
                return val_elem.text
    return None

def set_cell_value(row_elem, col_index, value):
    """在行元素中设置指定列的值"""
    if value is None:
        return

    row_num = int(row_elem.get('r'))
    target_ref = get_cell_ref(row_num, col_index)

    # 查找是否已存在该单元格
    cells = row_elem.findall('main:c', NS)
    cell_found = False

    for cell in cells:
        if cell.get('r') == target_ref:
            # 找到单元格，更新值
            val_elem = cell.find('main:v', NS)
            if val_elem is None:
                val_elem = ET.SubElement(cell, '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v')
            val_elem.text = str(value)
            cell_found = True
            break

    if not cell_found:
        # 单元格不存在，创建新单元格
        new_cell = ET.Element('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c')
        new_cell.set('r', target_ref)
        val_elem = ET.SubElement(new_cell, '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v')
        val_elem.text = str(value)
        row_elem.append(new_cell)

def get_sheet_file_mapping(workbook_xml, rels_xml):
    """获取工作表名称到文件的映射"""
    # 解析workbook.xml
    wb_tree = ET.parse(workbook_xml)
    wb_root = wb_tree.getroot()
    sheets = wb_root.findall('.//main:sheet', NS)

    # 解析关系文件
    rels_tree = ET.parse(rels_xml)
    rels_root = rels_tree.getroot()

    mapping = {}
    for sheet in sheets:
        sheet_name = sheet.get('name')
        sheet_id = sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')

        # 查找对应的文件
        for rel in rels_root:
            if rel.get('Id') == sheet_id:
                sheet_file = 'xl/' + rel.get('Target')
                mapping[sheet_name] = sheet_file
                break

    return mapping

def process_sheet(sheet_tree):
    """处理单个工作表的数据"""
    root = sheet_tree.getroot()
    rows = root.findall('.//main:row', NS)

    # 找到所有有收租日期的行（从第3行开始）
    data_rows = []
    for row in rows:
        row_num = int(row.get('r'))
        if row_num >= 3:
            rent_date = get_cell_value(row, COL_RENT_DATE)
            if rent_date:
                data_rows.append(row)

    if len(data_rows) < 2:
        print(f"    数据行少于2行，无需处理")
        return 0

    # 将第N+1行的抄表数据移到第N行
    fixed_count = 0
    for i in range(len(data_rows) - 1):
        current_row = data_rows[i]
        next_row = data_rows[i + 1]

        # 获取下一行的抄表数据
        next_meter_date = get_cell_value(next_row, COL_METER_DATE)
        next_water_meter = get_cell_value(next_row, COL_WATER_METER)
        next_elec_meter = get_cell_value(next_row, COL_ELEC_METER)

        # 移到当前行
        set_cell_value(current_row, COL_METER_DATE, next_meter_date)
        set_cell_value(current_row, COL_WATER_METER, next_water_meter)
        set_cell_value(current_row, COL_ELEC_METER, next_elec_meter)

        current_row_num = current_row.get('r')
        next_row_num = next_row.get('r')
        print(f"    行{current_row_num}: 从行{next_row_num}获取抄表数据 -> 日期={next_meter_date}, 水表={next_water_meter}, 电表={next_elec_meter}")
        fixed_count += 1

    return fixed_count

def main():
    print("="*60)
    print("收租表格整理工具（无依赖版本）")
    print("="*60)

    # 检查输入文件
    if not os.path.exists(INPUT_FILE):
        print(f"错误: 找不到输入文件 {INPUT_FILE}")
        return

    # 复制文件作为工作副本
    print(f"\n正在创建工作副本...")
    shutil.copy2(INPUT_FILE, OUTPUT_FILE)

    # 处理Excel文件
    print(f"\n正在处理 {OUTPUT_FILE}...")

    # 临时解压目录
    temp_dir = "temp_excel_extract"
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir)

    try:
        # 解压Excel文件
        with ZipFile(OUTPUT_FILE, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)

        # 获取工作表映射
        workbook_path = os.path.join(temp_dir, 'xl', 'workbook.xml')
        rels_path = os.path.join(temp_dir, 'xl', '_rels', 'workbook.xml.rels')

        with open(workbook_path, 'rb') as wb_file, open(rels_path, 'rb') as rels_file:
            sheet_mapping = get_sheet_file_mapping(wb_file, rels_file)

        # 处理每个房间工作表
        print(f"\n开始处理房间工作表...")
        total_fixed = 0

        for room_name in ROOM_SHEETS:
            if room_name in sheet_mapping:
                print(f"\n正在处理: {room_name}")
                sheet_file = sheet_mapping[room_name]
                sheet_path = os.path.join(temp_dir, sheet_file)

                # 解析工作表
                sheet_tree = ET.parse(sheet_path)

                # 处理数据
                fixed = process_sheet(sheet_tree)
                total_fixed += fixed

                # 保存修改
                sheet_tree.write(sheet_path, encoding='utf-8', xml_declaration=True)
                print(f"  完成! 处理了{fixed}行数据")
            else:
                print(f"\n警告: 找不到工作表 {room_name}")

        # 重新打包为Excel文件
        print(f"\n正在保存修改...")
        os.remove(OUTPUT_FILE)

        with ZipFile(OUTPUT_FILE, 'w') as zip_ref:
            for root, dirs, files in os.walk(temp_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, temp_dir)
                    zip_ref.write(file_path, arcname)

        print("\n" + "="*60)
        print("整理完成!")
        print(f"总共处理: {total_fixed}行数据")
        print(f"原文件: {INPUT_FILE}")
        print(f"新文件: {OUTPUT_FILE}")
        print("="*60)

    finally:
        # 清理临时文件
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
