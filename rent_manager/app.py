"""
收租管理系统 - 主应用
"""
import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from models import db, Tenant, Room, Rental, Payment, MeterReading, FeeStandard, Expense

app = Flask(__name__)

# 配置
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-here-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///database/rent_manager.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 初始化数据库
db.init_app(app)


@app.route('/')
def index():
    """首页 - 仪表板"""
    # 获取查询参数
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)

    # 默认为当前年月
    today = datetime.now()
    if not year or not month:
        year = today.year
        month = today.month

    # 统计数据
    total_rooms = Room.query.count()
    rented_rooms = Room.query.filter_by(status='rented').count()
    available_rooms = Room.query.filter_by(status='available').count()
    total_tenants = Tenant.query.count()

    # 该月收入
    first_day = datetime(year, month, 1).date()
    if month == 12:
        last_day = datetime(year + 1, 1, 1).date()
    else:
        last_day = datetime(year, month + 1, 1).date()

    monthly_income = db.session.query(db.func.sum(Payment.total_amount))\
        .filter(Payment.payment_date >= first_day)\
        .filter(Payment.payment_date < last_day)\
        .filter(Payment.status == 'paid').scalar() or 0

    # 该月支出
    monthly_expense = db.session.query(db.func.sum(Expense.amount))\
        .filter(Expense.year == year)\
        .filter(Expense.month == month).scalar() or 0

    # 净收入 = 收入 - 支出
    net_income = monthly_income - monthly_expense

    # 待收租金
    pending_payments = Payment.query.filter_by(status='pending').count()

    # 最近的收租记录
    recent_payments = db.session.query(Payment, Rental, Room, Tenant)\
        .join(Rental, Payment.rental_id == Rental.id)\
        .join(Room, Rental.room_id == Room.id)\
        .join(Tenant, Rental.tenant_id == Tenant.id)\
        .order_by(Payment.payment_date.desc())\
        .limit(10).all()

    # 获取当前水电单价
    current_year = today.year
    water_standard = FeeStandard.query.filter_by(year=current_year, item_name='水费').first()
    electricity_standard = FeeStandard.query.filter_by(year=current_year, item_name='电费').first()

    water_price = water_standard.unit_price if water_standard else 4.0
    electricity_price = electricity_standard.unit_price if electricity_standard else 1.0

    return render_template('index.html',
                         total_rooms=total_rooms,
                         rented_rooms=rented_rooms,
                         available_rooms=available_rooms,
                         total_tenants=total_tenants,
                         year=year,
                         month=month,
                         monthly_income=monthly_income,
                         monthly_expense=monthly_expense,
                         net_income=net_income,
                         pending_payments=pending_payments,
                         recent_payments=recent_payments,
                         water_price=water_price,
                         electricity_price=electricity_price)


@app.route('/rooms')
def rooms():
    """房间管理页面"""
    rooms = Room.query.all()
    return render_template('rooms.html', rooms=rooms)


@app.route('/rooms/add', methods=['GET', 'POST'])
def add_room():
    """添加房间"""
    if request.method == 'POST':
        room = Room(
            room_number=request.form['room_number'],
            room_type=request.form.get('room_type'),
            rent=float(request.form.get('rent', 0)),
            deposit=float(request.form.get('deposit', 0)),
            status='available'
        )
        db.session.add(room)
        db.session.commit()
        flash('房间添加成功！', 'success')
        return redirect(url_for('rooms'))

    return render_template('room_form.html', room=None)


@app.route('/rooms/edit/<int:id>', methods=['GET', 'POST'])
def edit_room(id):
    """编辑房间"""
    room = Room.query.get_or_404(id)

    if request.method == 'POST':
        room.room_number = request.form['room_number']
        room.room_type = request.form.get('room_type')
        room.rent = float(request.form.get('rent', 0))
        room.deposit = float(request.form.get('deposit', 0))
        room.status = request.form.get('status', 'available')
        db.session.commit()
        flash('房间更新成功！', 'success')
        return redirect(url_for('rooms'))

    return render_template('room_form.html', room=room)


@app.route('/rooms/delete/<int:id>', methods=['POST'])
def delete_room(id):
    """删除房间"""
    room = Room.query.get_or_404(id)
    db.session.delete(room)
    db.session.commit()
    flash('房间删除成功！', 'success')
    return redirect(url_for('rooms'))


@app.route('/tenants')
def tenants():
    """租客管理页面"""
    tenants = Tenant.query.all()
    return render_template('tenants.html', tenants=tenants)


@app.route('/tenants/add', methods=['GET', 'POST'])
def add_tenant():
    """添加租客"""
    if request.method == 'POST':
        tenant = Tenant(
            name=request.form['name'],
            phone=request.form.get('phone'),
            id_card=request.form.get('id_card'),
            address=request.form.get('address'),
            remark=request.form.get('remark')
        )

        if request.form.get('contract_start'):
            tenant.contract_start = datetime.strptime(request.form['contract_start'], '%Y-%m-%d').date()
        if request.form.get('contract_end'):
            tenant.contract_end = datetime.strptime(request.form['contract_end'], '%Y-%m-%d').date()

        db.session.add(tenant)
        db.session.commit()
        flash('租客添加成功！', 'success')
        return redirect(url_for('tenants'))

    return render_template('tenant_form.html', tenant=None)


@app.route('/tenants/edit/<int:id>', methods=['GET', 'POST'])
def edit_tenant(id):
    """编辑租客"""
    tenant = Tenant.query.get_or_404(id)

    if request.method == 'POST':
        tenant.name = request.form['name']
        tenant.phone = request.form.get('phone')
        tenant.id_card = request.form.get('id_card')
        tenant.address = request.form.get('address')
        tenant.remark = request.form.get('remark')

        if request.form.get('contract_start'):
            tenant.contract_start = datetime.strptime(request.form['contract_start'], '%Y-%m-%d').date()
        if request.form.get('contract_end'):
            tenant.contract_end = datetime.strptime(request.form['contract_end'], '%Y-%m-%d').date()

        db.session.commit()
        flash('租客更新成功！', 'success')
        return redirect(url_for('tenants'))

    return render_template('tenant_form.html', tenant=tenant)


@app.route('/tenants/delete/<int:id>', methods=['POST'])
def delete_tenant(id):
    """删除租客"""
    tenant = Tenant.query.get_or_404(id)
    db.session.delete(tenant)
    db.session.commit()
    flash('租客删除成功！', 'success')
    return redirect(url_for('tenants'))


@app.route('/payments')
def payments():
    """收租记录页面"""
    # 获取筛选参数
    room_id = request.args.get('room_id', type=int)
    status = request.args.get('status')
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', datetime.now().month, type=int)

    # 构建查询
    query = db.session.query(Payment, Rental, Room, Tenant)\
        .join(Rental, Payment.rental_id == Rental.id)\
        .join(Room, Rental.room_id == Room.id)\
        .join(Tenant, Rental.tenant_id == Tenant.id)

    # 按月份筛选
    if year and month:
        # 计算月份的开始和结束日期
        start_date = datetime(year, month, 1).date()
        if month == 12:
            end_date = datetime(year + 1, 1, 1).date()
        else:
            end_date = datetime(year, month + 1, 1).date()

        query = query.filter(Payment.payment_date >= start_date)\
                     .filter(Payment.payment_date < end_date)

    if room_id:
        query = query.filter(Room.id == room_id)
    if status:
        query = query.filter(Payment.status == status)

    # 按房号排序（升序），然后按日期排序
    payments = query.order_by(Room.room_number.asc(), Payment.payment_date.desc()).all()
    rooms = Room.query.all()

    return render_template('payments.html',
                         payments=payments,
                         rooms=rooms,
                         current_year=year,
                         current_month=month)


@app.route('/payments/add', methods=['GET', 'POST'])
def add_payment():
    """添加收租记录"""
    if request.method == 'POST':
        # 获取或创建租赁记录
        rental_id = request.form.get('rental_id', type=int)

        if not rental_id:
            # 创建新租赁
            tenant_id = request.form.get('tenant_id', type=int)
            room_id = request.form.get('room_id', type=int)

            rental = Rental(
                tenant_id=tenant_id,
                room_id=room_id,
                start_date=datetime.now().date(),
                is_active=True
            )
            db.session.add(rental)
            db.session.flush()
            rental_id = rental.id

        # 创建收租记录
        payment_date = datetime.strptime(request.form['payment_date'], '%Y-%m-%d').date()
        rent_amount = float(request.form.get('rent_amount', 0))
        network_fee = float(request.form.get('network_fee', 0))
        garbage_fee = float(request.form.get('garbage_fee', 0))
        water_fee = float(request.form.get('water_fee', 0))
        electricity_fee = float(request.form.get('electricity_fee', 0))
        other_fee = float(request.form.get('other_fee', 0))

        total = rent_amount + network_fee + garbage_fee + water_fee + electricity_fee + other_fee

        payment = Payment(
            rental_id=rental_id,
            payment_date=payment_date,
            rent_amount=rent_amount,
            network_fee=network_fee,
            garbage_fee=garbage_fee,
            water_fee=water_fee,
            electricity_fee=electricity_fee,
            other_fee=other_fee,
            total_amount=total,
            status=request.form.get('status', 'paid'),
            remark=request.form.get('remark')
        )
        db.session.add(payment)
        db.session.flush()

        # 添加抄表记录
        if request.form.get('reading_date'):
            reading_date = datetime.strptime(request.form['reading_date'], '%Y-%m-%d').date()
            water_reading = float(request.form.get('water_reading', 0))
            electricity_reading = float(request.form.get('electricity_reading', 0))

            # 计算用量（与上次抄表对比）
            last_reading = db.session.query(MeterReading)\
                .join(Payment)\
                .filter(Payment.rental_id == rental_id)\
                .filter(MeterReading.reading_date < reading_date)\
                .order_by(MeterReading.reading_date.desc())\
                .first()

            water_usage = 0
            electricity_usage = 0
            if last_reading:
                water_usage = water_reading - last_reading.water_reading
                electricity_usage = electricity_reading - last_reading.electricity_reading

            meter_reading = MeterReading(
                payment_id=payment.id,
                reading_date=reading_date,
                water_reading=water_reading,
                electricity_reading=electricity_reading,
                water_usage=water_usage,
                electricity_usage=electricity_usage
            )
            db.session.add(meter_reading)

        db.session.commit()
        flash('收租记录添加成功！', 'success')
        return redirect(url_for('payments'))

    # GET请求
    rooms = Room.query.filter_by(status='rented').all()
    tenants = Tenant.query.all()
    active_rentals = Rental.query.filter_by(is_active=True).all()

    return render_template('payment_form.html',
                         payment=None,
                         rooms=rooms,
                         tenants=tenants,
                         active_rentals=active_rentals,
                         today=datetime.now())


@app.route('/payments/edit/<int:id>', methods=['GET', 'POST'])
def edit_payment(id):
    """编辑收租记录"""
    payment = Payment.query.get_or_404(id)
    rental = Rental.query.get(payment.rental_id)

    if request.method == 'POST':
        # 更新收租记录
        payment.payment_date = datetime.strptime(request.form['payment_date'], '%Y-%m-%d').date()
        payment.rent_amount = float(request.form.get('rent_amount', 0))
        payment.network_fee = float(request.form.get('network_fee', 0))
        payment.garbage_fee = float(request.form.get('garbage_fee', 0))
        payment.water_fee = float(request.form.get('water_fee', 0))
        payment.electricity_fee = float(request.form.get('electricity_fee', 0))
        payment.other_fee = float(request.form.get('other_fee', 0))
        payment.total_amount = (payment.rent_amount + payment.network_fee + payment.garbage_fee +
                               payment.water_fee + payment.electricity_fee + payment.other_fee)
        payment.status = request.form.get('status', 'paid')
        payment.remark = request.form.get('remark')

        # 更新抄表记录
        if request.form.get('reading_date'):
            reading_date = datetime.strptime(request.form['reading_date'], '%Y-%m-%d').date()
            water_reading = float(request.form.get('water_reading', 0))
            electricity_reading = float(request.form.get('electricity_reading', 0))

            meter_reading = payment.meter_reading
            if meter_reading:
                meter_reading.reading_date = reading_date
                meter_reading.water_reading = water_reading
                meter_reading.electricity_reading = electricity_reading
            else:
                meter_reading = MeterReading(
                    payment_id=payment.id,
                    reading_date=reading_date,
                    water_reading=water_reading,
                    electricity_reading=electricity_reading,
                    water_usage=0,
                    electricity_usage=0
                )
                db.session.add(meter_reading)

        db.session.commit()
        flash('收租记录更新成功！', 'success')
        return redirect(url_for('payments'))

    # GET请求 - 获取上个月的抄表读数
    # 查找该租赁关系中，早于当前记录的最近一次抄表
    # 按收租日期排序，而不是抄表日期
    prev_reading = db.session.query(MeterReading)\
        .join(Payment)\
        .filter(Payment.rental_id == rental.id)\
        .filter(Payment.payment_date < payment.payment_date)\
        .order_by(Payment.payment_date.desc())\
        .first()

    rooms = Room.query.all()
    tenants = Tenant.query.all()

    return render_template('payment_edit_form.html',
                         payment=payment,
                         rental=rental,
                         rooms=rooms,
                         tenants=tenants,
                         prev_reading=prev_reading)


@app.route('/payments/delete/<int:id>', methods=['POST'])
def delete_payment(id):
    """删除收租记录"""
    payment = Payment.query.get_or_404(id)

    # 删除关联的抄表记录
    if payment.meter_reading:
        db.session.delete(payment.meter_reading)

    db.session.delete(payment)
    db.session.commit()
    flash('收租记录删除成功！', 'success')
    return redirect(url_for('payments'))


@app.route('/api/rental/<int:rental_id>/last_reading')
def get_last_reading(rental_id):
    """获取指定租赁的最后一次抄表记录（按收租日期）"""
    last_reading = db.session.query(MeterReading)\
        .join(Payment)\
        .filter(Payment.rental_id == rental_id)\
        .order_by(Payment.payment_date.desc())\
        .first()

    if last_reading:
        return jsonify({
            'water_reading': last_reading.water_reading,
            'electricity_reading': last_reading.electricity_reading,
            'reading_date': last_reading.reading_date.strftime('%Y-%m-%d')
        })
    return jsonify({})


@app.route('/api/fee_standards/update', methods=['POST'])
def update_fee_standards():
    """更新水电单价"""
    data = request.get_json()
    year = data.get('year', datetime.now().year)
    water_price = float(data.get('water_price', 4.0))
    electricity_price = float(data.get('electricity_price', 1.0))

    # 更新或创建水费标准
    water_standard = FeeStandard.query.filter_by(year=year, item_name='水费').first()
    if water_standard:
        water_standard.unit_price = water_price
    else:
        water_standard = FeeStandard(
            year=year,
            item_name='水费',
            unit_price=water_price,
            unit='元/吨'
        )
        db.session.add(water_standard)

    # 更新或创建电费标准
    electricity_standard = FeeStandard.query.filter_by(year=year, item_name='电费').first()
    if electricity_standard:
        electricity_standard.unit_price = electricity_price
    else:
        electricity_standard = FeeStandard(
            year=year,
            item_name='电费',
            unit_price=electricity_price,
            unit='元/度'
        )
        db.session.add(electricity_standard)

    db.session.commit()

    return jsonify({
        'success': True,
        'message': '水电单价更新成功',
        'water_price': water_price,
        'electricity_price': electricity_price
    })


@app.route('/api/fee_standards/current')
def get_current_fee_standards():
    """获取当前年份的水电单价"""
    year = request.args.get('year', datetime.now().year, type=int)

    water_standard = FeeStandard.query.filter_by(year=year, item_name='水费').first()
    electricity_standard = FeeStandard.query.filter_by(year=year, item_name='电费').first()

    return jsonify({
        'year': year,
        'water_price': water_standard.unit_price if water_standard else 4.0,
        'electricity_price': electricity_standard.unit_price if electricity_standard else 1.0
    })


@app.route('/reports')
def reports():
    """报表页面"""
    # 月度收入和支出统计
    year = request.args.get('year', datetime.now().year, type=int)

    monthly_data = []
    for month in range(1, 13):
        start_date = datetime(year, month, 1).date()  # 转换为 date 类型
        if month == 12:
            end_date = datetime(year + 1, 1, 1).date()
        else:
            end_date = datetime(year, month + 1, 1).date()

        # 收入
        income = db.session.query(db.func.sum(Payment.total_amount))\
            .filter(Payment.payment_date >= start_date)\
            .filter(Payment.payment_date < end_date)\
            .filter(Payment.status == 'paid').scalar() or 0

        # 支出
        expense = db.session.query(db.func.sum(Expense.amount))\
            .filter(Expense.year == year)\
            .filter(Expense.month == month).scalar() or 0

        # 净收入
        net_income = float(income) - float(expense)

        monthly_data.append({
            'month': month,
            'income': float(income),
            'expense': float(expense),
            'net_income': net_income
        })

    # 房间收入排名
    room_income = db.session.query(
        Room.room_number,
        db.func.sum(Payment.total_amount).label('total')
    ).join(Rental, Room.id == Rental.room_id)\
     .join(Payment, Rental.id == Payment.rental_id)\
     .filter(Payment.status == 'paid')\
     .group_by(Room.room_number)\
     .order_by(db.desc('total'))\
     .all()

    # 计算年度总计
    year_total_income = sum(item['income'] for item in monthly_data)
    year_total_expense = sum(item['expense'] for item in monthly_data)
    year_net_income = sum(item['net_income'] for item in monthly_data)

    return render_template('reports.html',
                         monthly_data=monthly_data,
                         room_income=room_income,
                         year=year,
                         year_total_income=year_total_income,
                         year_total_expense=year_total_expense,
                         year_net_income=year_net_income)



@app.route('/import_excel', methods=['GET', 'POST'])
def import_excel():
    """从Excel导入数据"""
    if request.method == 'POST':
        # 这里可以添加从整理后的Excel导入数据的逻辑
        flash('Excel导入功能开发中...', 'info')
        return redirect(url_for('index'))

    return render_template('import_excel.html')


def init_database():
    """初始化数据库"""
    with app.app_context():
        db.create_all()
        print("数据库初始化完成！")


@app.route('/payments/export/<int:room_id>')
def export_payments(room_id):
    """导出房间收租记录（可打印为PDF）"""
    from datetime import datetime

    # 获取年月参数
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', datetime.now().month, type=int)

    room = Room.query.get_or_404(room_id)

    # 获取该房间在指定年月的所有收租记录
    start_date = f'{year}-{month:02d}-01'
    if month == 12:
        end_date = f'{year+1}-01-01'
    else:
        end_date = f'{year}-{month+1:02d}-01'

    payments = db.session.query(Payment)\
        .join(Rental)\
        .filter(Rental.room_id == room_id)\
        .filter(Payment.payment_date >= start_date)\
        .filter(Payment.payment_date < end_date)\
        .order_by(Payment.payment_date)\
        .all()

    # 计算总计
    total_rent = sum(p.rent_amount for p in payments)
    total_fees = sum(p.total_amount - p.rent_amount for p in payments)
    total_amount = sum(p.total_amount for p in payments)

    return render_template('payment_export.html',
                         room=room,
                         payments=payments,
                         year=year,
                         month=month,
                         total_rent=total_rent,
                         total_fees=total_fees,
                         total_amount=total_amount,
                         now=datetime.now())  # 传递datetime.now函数


@app.route('/expenses')
def expenses():
    """支出管理页面"""
    # 获取查询参数
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)

    # 默认为当前年月
    if not year or not month:
        today = datetime.now()
        year = today.year
        month = today.month

    # 查询该月的支出记录
    expenses_list = Expense.query.filter_by(year=year, month=month)\
        .order_by(Expense.expense_date.desc()).all()

    # 计算该月总支出
    total_expense = sum(e.amount for e in expenses_list)

    # 按类别统计
    category_stats = {}
    for expense in expenses_list:
        if expense.category not in category_stats:
            category_stats[expense.category] = 0
        category_stats[expense.category] += expense.amount

    return render_template('expenses.html',
                         expenses=expenses_list,
                         year=year,
                         month=month,
                         total_expense=total_expense,
                         category_stats=category_stats)


@app.route('/expenses/add', methods=['POST'])
def add_expense():
    """添加支出记录"""
    try:
        expense_date = datetime.strptime(request.form['expense_date'], '%Y-%m-%d').date()
        category = request.form['category']
        amount = float(request.form['amount'])
        description = request.form.get('description', '')
        remark = request.form.get('remark', '')

        expense = Expense(
            expense_date=expense_date,
            year=expense_date.year,
            month=expense_date.month,
            category=category,
            amount=amount,
            description=description,
            remark=remark
        )

        db.session.add(expense)
        db.session.commit()

        flash('支出记录添加成功', 'success')
    except Exception as e:
        flash(f'添加失败: {str(e)}', 'error')

    return redirect(url_for('expenses', year=expense_date.year, month=expense_date.month))


@app.route('/expenses/delete/<int:expense_id>', methods=['POST'])
def delete_expense(expense_id):
    """删除支出记录"""
    try:
        expense = Expense.query.get_or_404(expense_id)
        year = expense.year
        month = expense.month

        db.session.delete(expense)
        db.session.commit()

        flash('支出记录删除成功', 'success')
    except Exception as e:
        flash(f'删除失败: {str(e)}', 'error')

    return redirect(url_for('expenses', year=year, month=month))


@app.route('/expenses/edit/<int:expense_id>', methods=['POST'])
def edit_expense(expense_id):
    """编辑支出记录"""
    try:
        expense = Expense.query.get_or_404(expense_id)

        expense_date = datetime.strptime(request.form['expense_date'], '%Y-%m-%d').date()
        expense.expense_date = expense_date
        expense.year = expense_date.year
        expense.month = expense_date.month
        expense.category = request.form['category']
        expense.amount = float(request.form['amount'])
        expense.description = request.form.get('description', '')
        expense.remark = request.form.get('remark', '')

        db.session.commit()

        flash('支出记录更新成功', 'success')
    except Exception as e:
        flash(f'更新失败: {str(e)}', 'error')

    return redirect(url_for('expenses', year=expense.year, month=expense.month))


if __name__ == '__main__':
    # 确保数据库目录存在
    os.makedirs('database', exist_ok=True)

    # 初始化数据库
    init_database()

    # 运行应用
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    app.run(debug=debug, host='0.0.0.0', port=port)
