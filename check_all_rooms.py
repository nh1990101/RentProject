"""
检查所有房间的抄表日期和收租日期对应情况
"""
import sqlite3
from datetime import datetime

conn = sqlite3.connect('rent_manager/database/rent_manager.db')
cursor = conn.cursor()

# 获取所有房间2026年3-6月的数据
cursor.execute('''
    SELECT r.room_number, p.id, p.payment_date, mr.reading_date, mr.water_reading, mr.electricity_reading
    FROM payments p
    LEFT JOIN meter_readings mr ON mr.payment_id = p.id
    JOIN rentals rl ON rl.id = p.rental_id
    JOIN rooms r ON r.id = rl.room_id
    WHERE p.payment_date >= '2026-03-01' AND p.payment_date <= '2026-06-30'
    ORDER BY r.room_number, p.payment_date
''')

results = cursor.fetchall()

print('='*100)
print('所有房间 2026年3-6月 收租日期与抄表日期对应检查')
print('='*100)
print(f'{"房间":<8} | {"Payment ID":<12} | {"收租日期":<12} | {"抄表日期":<12} | {"水表(吨)":<10} | {"电表(度)":<10} | {"状态"}')
print('-'*100)

current_room = None
issues = []

for row in results:
    room, pid, payment_date, reading_date, water, elec = row

    if room != current_room:
        if current_room:
            print('-'*100)
        current_room = room

    # 检查日期是否对应
    status = 'OK'
    if reading_date is None:
        status = 'NO READING'
        issues.append((room, pid, payment_date, '缺少抄表记录'))
    elif payment_date != reading_date:
        # 允许几天的差异
        pd = datetime.strptime(payment_date, '%Y-%m-%d')
        rd = datetime.strptime(reading_date, '%Y-%m-%d')
        diff_days = abs((pd - rd).days)
        if diff_days > 5:
            status = f'DATE MISMATCH ({diff_days}d)'
            issues.append((room, pid, payment_date, f'日期不匹配({diff_days}天)'))

    water_str = f'{water:.1f}' if water else '-'
    elec_str = f'{elec:.1f}' if elec else '-'
    reading_str = reading_date if reading_date else '-'

    print(f'{room:<8} | {pid:<12} | {payment_date:<12} | {reading_str:<12} | {water_str:<10} | {elec_str:<10} | {status}')

print('='*100)

if issues:
    print(f'\n发现 {len(issues)} 个问题:')
    print('-'*100)
    for room, pid, payment_date, issue in issues:
        print(f'  {room} - Payment ID {pid} ({payment_date}): {issue}')
else:
    print('\n全部检查通过!')

conn.close()
