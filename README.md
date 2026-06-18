# 收租管理系统

一个简单易用的收租管理系统，支持房间管理、租客管理、收租记录、支出管理和统计报表。

## 功能特点

- 📊 **仪表板**：实时查看房间状态、收入支出统计
- 🏠 **房间管理**：管理房间信息、租金、押金
- 👥 **租客管理**：记录租客信息、合同期限
- 💰 **收租记录**：记录每月租金、水电费、网费、垃圾费等
- 💸 **支出管理**：记录各项支出费用
- 📈 **统计报表**：月度/年度收入支出对比分析
- 📱 **移动端适配**：响应式设计，手机访问友好

## 本地运行

### 环境要求
- Python 3.8+

### 安装步骤

1. 克隆项目
```bash
git clone <your-repo-url>
cd RentData
```

2. 安装依赖
```bash
cd rent_manager
pip install -r requirements.txt
```

3. 运行应用
```bash
python app.py
```

4. 访问系统
打开浏览器访问：http://localhost:5000

## 部署到Render

### 步骤1：准备GitHub仓库

1. 在GitHub创建新仓库（private或public）
2. 上传代码到GitHub：

```bash
cd D:\RentData
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```

### 步骤2：在Render部署

1. 访问 https://render.com 并注册/登录
2. 点击 "New" -> "Web Service"
3. 连接你的GitHub仓库
4. 配置部署参数：
   - **Name**: `rent-manager`（或你喜欢的名字）
   - **Region**: `Singapore`（新加坡，速度较快）
   - **Branch**: `main`
   - **Root Directory**: 留空
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r rent_manager/requirements.txt`
   - **Start Command**: `cd rent_manager && python app.py`

5. 添加环境变量（Environment Variables）：
   - `FLASK_ENV` = `production`
   - `SECRET_KEY` = `<生成一个随机字符串>`（例如：`your-super-secret-key-123456`）
   - `PORT` = `10000`（Render会自动设置）

6. 选择 **Free Plan**

7. 点击 **Create Web Service**

### 步骤3：等待部署

- 首次部署需要5-10分钟
- 部署完成后，Render会提供一个访问URL（如：`https://rent-manager-xxxx.onrender.com`）
- 首次访问需要等待约30秒（免费版会休眠）

## 注意事项

### ⚠️ 免费版限制

1. **服务休眠**：
   - 15分钟无访问会自动休眠
   - 下次访问需等待30秒唤醒
   - 适合个人使用，不适合高流量场景

2. **数据持久化**：
   - 免费版使用SQLite数据库
   - 数据存储在服务器本地磁盘
   - 重新部署时数据会丢失
   - **建议定期备份数据**

3. **备份数据的方法**：
   - 在本地运行时，数据库文件在 `rent_manager/database/rent_manager.db`
   - 定期下载备份该文件
   - 也可以导出Excel记录

### 🔒 安全建议

1. **不要上传敏感数据到GitHub**：
   - `.gitignore` 已配置排除数据库文件和Excel文件
   - 确认这些文件不会被上传

2. **修改默认密钥**：
   - 在Render环境变量中设置强密码的 `SECRET_KEY`

3. **访问控制**：
   - 当前系统无登录验证
   - 建议只分享给信任的人
   - 或添加基本认证

## 技术栈

- **后端**: Flask (Python)
- **数据库**: SQLite
- **前端**: Bootstrap 5, Chart.js
- **部署**: Render

## 开发者

收租管理系统 v1.0

---

如有问题，请在GitHub Issues中提出。
