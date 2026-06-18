# 收租管理系统

一个基于 Flask + SQLite + Bootstrap 的收租管理后台系统，用于管理出租房的租客信息、收租记录、水电表抄表等。

## 功能特性

✅ **仪表板** - 实时查看房间、租客、收入统计
✅ **房间管理** - 管理房间信息（房号、类型、租金、押金、状态）
✅ **租客管理** - 管理租客资料（姓名、电话、身份证、合同期限）
✅ **收租记录** - 记录每月收租详情（租金、水电费、网络费等）
✅ **抄表管理** - 记录水电表读数，自动计算用量
✅ **统计报表** - 月度收入趋势图、房间收入排名
🚧 **Excel导入** - 从整理后的Excel导入历史数据（开发中）

## 技术栈

- **后端**: Python 3.x + Flask 3.0
- **数据库**: SQLite
- **前端**: Bootstrap 5 + Bootstrap Icons
- **图表**: Chart.js

## 安装步骤

### 1. 安装依赖

```bash
cd rent_manager
pip install -r requirements.txt
```

如果网络有问题，可以使用国内镜像：

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2. 初始化数据库

首次运行时会自动创建数据库：

```bash
python app.py
```

### 3. 访问系统

打开浏览器访问：

```
http://localhost:5000
```

如果需要局域网访问（手机、其他电脑），访问：

```
http://你的电脑IP:5000
```

查看本机IP：
- Windows: 打开CMD输入 `ipconfig`
- Mac/Linux: 打开终端输入 `ifconfig`

## 使用指南

### 基本流程

1. **添加房间** - 先在"房间管理"中添加所有房间信息
2. **添加租客** - 在"租客管理"中添加租客资料
3. **录入收租记录** - 在"收租记录"中添加每月的收租和抄表数据

### 添加收租记录

有两种方式：

**方式1：选择已有租赁关系**
- 如果租客已经在租，直接选择"房间-租客"关系
- 系统会自动填充租金和显示上次抄表数据

**方式2：新建租赁关系**
- 如果是新租客入住，选择房间和租客
- 首次录入时设置初始抄表读数

### 费用计算

- **租金**: 可以从房间信息自动填充
- **水电费**: 手动输入金额，或根据抄表用量计算
- **其他费用**: 网络费、垃圾费等固定费用
- **总金额**: 系统自动计算所有费用总和

### 查看报表

在"统计报表"页面可以：
- 查看月度收入趋势图
- 查看各房间历史收入排名
- 切换不同年份查看

## 目录结构

```
rent_manager/
├── app.py              # 主应用程序
├── models.py           # 数据模型
├── requirements.txt    # Python依赖
├── database/           # 数据库目录
│   └── rent_manager.db # SQLite数据库文件
├── templates/          # HTML模板
│   ├── base.html       # 基础布局
│   ├── index.html      # 仪表板
│   ├── rooms.html      # 房间列表
│   ├── room_form.html  # 房间表单
│   ├── tenants.html    # 租客列表
│   ├── tenant_form.html # 租客表单
│   ├── payments.html   # 收租记录
│   ├── payment_form.html # 收租表单
│   ├── reports.html    # 统计报表
│   └── import_excel.html # Excel导入
└── static/             # 静态文件
    ├── css/
    └── js/
```

## 数据库表结构

- **tenants** - 租客信息
- **rooms** - 房间信息
- **rentals** - 租赁关系（租客-房间）
- **payments** - 收租记录
- **meter_readings** - 抄表记录
- **fee_standards** - 收费标准

## 常见问题

### 1. 端口被占用

如果5000端口被占用，可以修改 `app.py` 最后一行：

```python
app.run(debug=True, host='0.0.0.0', port=8080)  # 改为8080或其他端口
```

### 2. 数据备份

数据库文件位于 `database/rent_manager.db`，定期复制此文件即可备份。

### 3. 修改密钥

生产环境请修改 `app.py` 中的 SECRET_KEY：

```python
app.config['SECRET_KEY'] = '你的随机密钥'
```

### 4. Excel导入功能

Excel导入功能正在开发中，目前可以手动录入数据。

## 后续开发计划

- [ ] Excel批量导入历史数据
- [ ] 导出Excel报表
- [ ] 生成收租账单PDF
- [ ] 短信/邮件收租提醒
- [ ] 移动端优化
- [ ] 用户登录认证

## 联系方式

如有问题或建议，欢迎反馈！

## 许可证

MIT License
