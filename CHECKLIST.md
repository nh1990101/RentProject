# 部署前检查清单

## ✅ 文件检查

- [x] `render.yaml` - Render配置文件
- [x] `.gitignore` - 忽略敏感文件
- [x] `README.md` - 项目说明
- [x] `DEPLOY.md` - 部署指南
- [x] `rent_manager/requirements.txt` - Python依赖
- [x] `rent_manager/app.py` - 主应用（已适配生产环境）

## ✅ 代码检查

- [x] app.py使用环境变量配置
- [x] 支持动态端口（PORT环境变量）
- [x] 生产环境关闭debug模式
- [x] 移动端适配完成

## 📝 部署步骤

### 1. 创建GitHub仓库
```bash
# 在GitHub网站创建新仓库（可以是private）
# 复制仓库URL
```

### 2. 上传代码
```bash
cd D:\RentData
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <你的GitHub仓库URL>
git push -u origin main
```

### 3. 部署到Render
1. 访问 https://render.com
2. 用GitHub登录
3. 点击 "New" -> "Web Service"
4. 选择你的GitHub仓库
5. 配置：
   - **Build Command**: `pip install -r rent_manager/requirements.txt`
   - **Start Command**: `cd rent_manager && python app.py`
6. 添加环境变量：
   - `FLASK_ENV` = `production`
   - `SECRET_KEY` = `<随机字符串>`
7. 选择 Free Plan
8. 点击 "Create Web Service"

### 4. 等待部署完成
- 查看Logs确认部署状态
- 部署成功后访问提供的URL

## ⚠️ 重要提醒

### 数据安全
- ❌ **不要**上传真实的数据库文件到GitHub
- ❌ **不要**上传包含真实数据的Excel文件
- ✅ `.gitignore`已配置排除这些文件

### 首次部署
- Render会创建一个空数据库
- 你需要重新添加房间和租客数据
- 或者在本地导出Excel，部署后再导入

### 定期备份
- 免费版重新部署会清空数据
- 建议每周备份数据库文件
- 或定期导出Excel记录

## 🔧 可选优化

### 添加登录验证（可选）
当前系统无登录功能，任何人知道URL都能访问。如需添加：
- 可以使用Flask-Login
- 或使用Render的基本认证功能

### 保持服务活跃（可选）
免费版15分钟无访问会休眠，可使用：
- UptimeRobot (https://uptimerobot.com) 定时ping
- 每5分钟访问一次URL保持活跃

### 数据库持久化（需付费）
- 升级到Render付费版
- 或使用外部数据库服务（如Supabase）

## 📞 获取帮助

遇到问题？检查：
1. Render的Logs标签查看错误
2. 确认requirements.txt路径正确
3. 查看DEPLOY.md中的常见问题

---

准备好了就开始部署吧！🚀
