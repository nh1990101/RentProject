"""
详细检查所有房间的水电表数据
"""
import sqlite3

conn = sqlite3.connect('rent_manager/database/rent_manager.db')
cursor = conn.cursor()

# 获取所有房间2026年3-6月的详细数据
cursor.execute('''
    SELECT r.room_number, p.id, p.payment_date, mr.reading_date,
           mr.water_reading, mr.electricity_reading
    FROM payments p
    JOIN meter_readings mr ON mr.payment_id = p.id
    JOIN rentals rl ON rl.id = p.rental_id
    JOIN rooms r ON r.id = rl.room_id
    WHERE p.payment_date >= '2026-03-01' AND p.payment_date <= '2026-06-30'
    ORDER BY r.room_number, p.payment_date
''')

results = cursor.fetchall()

print('='*120)
print('所有房间 2026年3-6月 详细数据检查')
print('='*120)
print(f'{"房间":<10} | {"Payment ID":<12} | {"收租日期":<12} | {"水表(吨)":<12} | {"电表(度)":<12} | {"月用水":<10} | {"月用电"}')
print('-'*120)

current_room = None
prev_water = None
prev_elec = None

room_data = {}

for row in results:
    room, pid, payment_date, reading_date, water, elec = row

    if room != current_room:
        if current_room:
            print('-'*120)
        current_room = room
        prev_water = None
        prev_elec = None
        room_data[room] = []

    # 计算用量
    water_usage = f'{water - prev_water:.1f}' if prev_water else '-'
    elec_usage = f'{elec - prev_elec:.1f}' if prev_elec else '-'

    print(f'{room:<10} | {pid:<12} | {payment_date:<12} | {water:<12.1f} | {elec:<12.1f} | {water_usage:<10} | {elec_usage}')

    room_data[room].append({
        'payment_id': pid,
        'date': payment_date,
        'water': water,
        'elec': elec,
        'water_usage': water - prev_water if prev_water else 0,
        'elec_usage': elec - prev_elec if prev_elec else 0
    })

    prev_water = water
    prev_elec = elec

print('='*120)

# 分析异常数据
print('\n异常数据分析:')
print('='*120)

issues_found = False

for room, data in room_data.items():
    room_issues = []

    for i in range(1, len(data)):
        # 检查水表用量异常（负数或过大）
        if data[i]['water_usage'] < 0:
            room_issues.append(f"  {data[i]['date']}: 水表用量为负 ({data[i]['water_usage']:.1f}吨)")
        elif data[i]['water_usage'] == 0:
            room_issues.append(f"  {data[i]['date']}: 水表无变化 (可能数据重复)")
        elif data[i]['water_usage'] > 50:
            room_issues.append(f"  {data[i]['date']}: 水表用量过大 ({data[i]['water_usage']:.1f}吨)")

        # 检查电表用量异常
        if data[i]['elec_usage'] < 0:
            room_issues.append(f"  {data[i]['date']}: 电表用量为负 ({data[i]['elec_usage']:.1f}度)")
        elif data[i]['elec_usage'] == 0:
            room_issues.append(f"  {data[i]['date']}: 电表无变化 (可能数据重复)")
        elif data[i]['elec_usage'] > 1000:
            room_issues.append(f"  {data[i]['date']}: 电表用量过大 ({data[i]['elec_usage']:.1f}度)")

    if room_issues:
        issues_found = True
        print(f'\n{room}:')
        for issue in room_issues:
            print(issue)

if not issues_found:
    print('\n未发现明显异常数据！')

conn.close()

print('\n' + '='*120)
print('检查完成！请核对以上数据，如有错误请告知具体房间和月份的正确读数。')
print('='*120)
