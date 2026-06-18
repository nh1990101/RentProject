#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
收租表格整理脚本
功能：将每个房间的抄表日期和收租日期对齐到同一行
"""

import openpyxl
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta
import os

# 配置
INPUT_FILE = "收租记录清单 2026.5.2.xlsx"
OUTPUT_FILE = "收租记录清单_整理后.xlsx"
ROOM_SHEETS = ["101房", "102房", "201房", "202房", "301房", "302房"]

# 列位置配置（根据202房的结构）
COL_TENANT = 'A'      # 租客姓名
COL_RENT_DATE = 'B'   # 收租日期
COL_RENT = 'C'        # 租金
COL_NETWORK = 'D'     # 网络费
COL_GARBAGE = 'E'     # 垃圾费
COL_WATER_FEE = 'F'   # 水费
COL_ELEC_FEE = 'G'    # 电费
COL_TOTAL = 'H'       # 总和
COL_STATUS = 'I'      # 状态
COL_METER_DATE = 'K'  # 抄表日期
COL_WATER_METER = 'L' # 水表读数
COL_ELEC_METER = 'M'  # 电表读数

def convert_excel_date(excel_date):
    """将Excel日期数字转换为日期对象"""
    if isinstance(excel_date, (int, float)):
        # Excel日期从1900年1月1日开始计算
        # Python datetime从1899年12月30日开始计算
        return datetime(1899, 12, 30) + timedelta(days=excel_date)
    return excel_date

def process_room_sheet(ws):
    """
    处理单个房间的工作表
    将抄表数据对齐：下一行的抄表数据移到当前行，但保留原始抄表日期

    业务逻辑：
    - 每月1号收租时抄表
    - 当前行应该记录：本次收租日期 + 本次抄表数据（包含真实的抄表日期）
    - 下次收租时，用（下次抄表 - 本次抄表）计算水电费

    当前问题：
    - 第N行的抄表数据实际上是上个月的
    - 需要将第N+1行的抄表数据（日期、水表、电表）完整移到第N行
    - 保留原始的真实抄表日期
    """
    print(f"  正在处理工作表: {ws.title}")

    # 找到数据起始行（第3行开始是数据）
    data_start_row = 3
    max_row = ws.max_row

    # 第一遍：收集所有有收租日期的行
    rows_with_rent = []
    for row_num in range(data_start_row, max_row + 1):
        rent_date = ws[f'{COL_RENT_DATE}{row_num}'].value
        if rent_date:
            rows_with_rent.append(row_num)

    if len(rows_with_rent) < 2:
        print(f"  数据行少于2行，无需处理")
        return

    # 第二遍：将第N+1行的抄表数据（包含日期）移到第N行
    fixed_count = 0
    for i in range(len(rows_with_rent) - 1):
        current_row = rows_with_rent[i]
        next_row = rows_with_rent[i + 1]

        # 获取下一行的抄表数据（包括真实的抄表日期）
        next_meter_date = ws[f'{COL_METER_DATE}{next_row}'].value
        next_water_meter = ws[f'{COL_WATER_METER}{next_row}'].value
        next_elec_meter = ws[f'{COL_ELEC_METER}{next_row}'].value

        # 将下一行的抄表数据完整移到当前行（保留原始日期）
        ws[f'{COL_METER_DATE}{current_row}'].value = next_meter_date
        ws[f'{COL_WATER_METER}{current_row}'].value = next_water_meter
        ws[f'{COL_ELEC_METER}{current_row}'].value = next_elec_meter

        print(f"    行{current_row}: 从行{next_row}获取抄表数据 -> 日期={next_meter_date}, 水表={next_water_meter}, 电表={next_elec_meter}")
        fixed_count += 1

    # 最后一行保持不变（它的抄表数据是最新的）
    last_row = rows_with_rent[-1]
    print(f"    行{last_row}: 最后一行，保持原样")

    print(f"  完成! 处理了{fixed_count}行数据")

def main():
    print("="*60)
    print("收租表格整理工具")
    print("="*60)

    # 检查输入文件是否存在
    if not os.path.exists(INPUT_FILE):
        print(f"错误: 找不到输入文件 {INPUT_FILE}")
        return

    # 加载工作簿
    print(f"\n正在加载文件: {INPUT_FILE}")
    wb = openpyxl.load_workbook(INPUT_FILE)

    # 处理每个房间的工作表
    print(f"\n开始处理房间工作表...")
    for sheet_name in ROOM_SHEETS:
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            process_room_sheet(ws)
        else:
            print(f"  警告: 找不到工作表 {sheet_name}")

    # 保存到新文件
    print(f"\n正在保存到: {OUTPUT_FILE}")
    wb.save(OUTPUT_FILE)

    print("\n" + "="*60)
    print("整理完成!")
    print(f"原文件: {INPUT_FILE}")
    print(f"新文件: {OUTPUT_FILE}")
    print("="*60)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
