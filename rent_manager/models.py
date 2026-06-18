"""
收租管理系统 - 数据模型
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Tenant(db.Model):
    """租客信息表"""
    __tablename__ = 'tenants'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    id_card = db.Column(db.String(20))
    address = db.Column(db.String(200))
    contract_start = db.Column(db.Date)
    contract_end = db.Column(db.Date)
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    # 关联到租赁记录
    rentals = db.relationship('Rental', backref='tenant', lazy=True)


class Room(db.Model):
    """房间信息表"""
    __tablename__ = 'rooms'

    id = db.Column(db.Integer, primary_key=True)
    room_number = db.Column(db.String(20), unique=True, nullable=False)  # 如: 101房
    room_type = db.Column(db.String(50))  # 一房一厅/两房一厅等
    rent = db.Column(db.Float, default=0)  # 租金
    deposit = db.Column(db.Float, default=0)  # 押金
    status = db.Column(db.String(20), default='available')  # available/rented/maintenance
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    # 关联到租赁记录
    rentals = db.relationship('Rental', backref='room', lazy=True)


class Rental(db.Model):
    """租赁记录表（租客-房间关联）"""
    __tablename__ = 'rentals'

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)  # 是否当前租赁
    created_at = db.Column(db.DateTime, default=datetime.now)

    # 关联到收租记录
    payments = db.relationship('Payment', backref='rental', lazy=True)


class Payment(db.Model):
    """收租记录表"""
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True)
    rental_id = db.Column(db.Integer, db.ForeignKey('rentals.id'), nullable=False)
    payment_date = db.Column(db.Date, nullable=False)  # 收租日期
    rent_amount = db.Column(db.Float, default=0)  # 租金
    network_fee = db.Column(db.Float, default=0)  # 网络费
    garbage_fee = db.Column(db.Float, default=0)  # 垃圾费
    water_fee = db.Column(db.Float, default=0)  # 水费
    electricity_fee = db.Column(db.Float, default=0)  # 电费
    other_fee = db.Column(db.Float, default=0)  # 其他费用
    total_amount = db.Column(db.Float, default=0)  # 总金额
    status = db.Column(db.String(20), default='pending')  # pending/paid/overdue
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    # 关联到抄表记录
    meter_reading = db.relationship('MeterReading', backref='payment', uselist=False)


class MeterReading(db.Model):
    """抄表记录表"""
    __tablename__ = 'meter_readings'

    id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey('payments.id'), nullable=False)
    reading_date = db.Column(db.Date, nullable=False)  # 抄表日期
    water_reading = db.Column(db.Float, default=0)  # 水表读数（吨）
    electricity_reading = db.Column(db.Float, default=0)  # 电表读数（度）
    water_usage = db.Column(db.Float, default=0)  # 用水量
    electricity_usage = db.Column(db.Float, default=0)  # 用电量
    created_at = db.Column(db.DateTime, default=datetime.now)


class FeeStandard(db.Model):
    """收费标准表"""
    __tablename__ = 'fee_standards'

    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, nullable=False)  # 年份
    item_name = db.Column(db.String(50), nullable=False)  # 项目名称
    unit_price = db.Column(db.Float, default=0)  # 单价
    unit = db.Column(db.String(20))  # 单位
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)


class Expense(db.Model):
    """支出记录表"""
    __tablename__ = 'expenses'

    id = db.Column(db.Integer, primary_key=True)
    expense_date = db.Column(db.Date, nullable=False)  # 支出日期
    year = db.Column(db.Integer, nullable=False)  # 年份
    month = db.Column(db.Integer, nullable=False)  # 月份
    category = db.Column(db.String(50), nullable=False)  # 支出类别（水费/电费/物业费/维修费等）
    amount = db.Column(db.Float, default=0)  # 支出金额
    description = db.Column(db.String(200))  # 描述
    remark = db.Column(db.Text)  # 备注
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
