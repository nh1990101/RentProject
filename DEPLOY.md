# 快速部署到Render指南

## 前置准备

✅ GitHub账号
✅ Render账号（https://render.com - 用GitHub登录即可）

## 部署步骤

### 1️⃣ 上传代码到GitHub

#### 方式A：使用命令行（推荐）
```bash
# 1. 打开命令行，进入项目目录
cd D:\RentData

# 2. 初始化Git（如果还没初始化）
git init

# 3. 添加所有文件
git add .

# 4. 提交
git commit -m "收租管理系统首次提交"

# 5. 在GitHub创建新仓库后，连接远程仓库
git remote add origin https://github.com/你的用户名/rent-manager.git

# 6. 推送代码
git branch -M main
git push -u origin main
```

#### 方式B：使用GitHub Desktop
1. 下载安装 GitHub Desktop
2. File -> Add Local Repository -> 选择 `D:\RentData`
3. Publish repository 发布到GitHub

---

### 2️⃣ 在Render部署

1. **登录Render**
   - 访问 https://render.com
   - 用GitHub账号登录

2. **创建Web Service**
   - 点击右上角 "New +" 
   - 选择 "Web Service"

3. **连接GitHub仓库**
   - 点击 "Connect a repository"
   - 授权Render访问GitHub
   - 选择你刚创建的 `rent-manager` 仓库

4. **配置部署参数**
   ```
   Name: rent-manager
   Region: Singapore
   Branch: main
   Runtime: Python 3
   Build Command: pip install -r rent_manager/requirements.txt
   Start Command: cd rent_manager && python app.py
   ```

5. **添加环境变量（Environment Variables）**
   点击 "Add Environment Variable"，添加：
   ```
   FLASK_ENV = production
   SECRET_KEY = 请随机生成一个长字符串，如：abc123xyz789secret
   ```

6. **选择免费计划**
   - Instance Type: Free
   - 点击 "Create Web Service"

7. **等待部署**
   - 首次部署约5-10分钟
   - 可以在 "Logs" 标签查看部署进度
   - 看到 "Running on http://0.0.0.0:10000" 表示成功

8. **访问系统**
   - 部署完成后，顶部会显示访问URL
   - 例如：`https://rent-manager-xxxx.onrender.com`
   - 首次访问需等待30秒唤醒服务

---

### 3️⃣ 验证部署

访问你的网站，检查：
- ✅ 首页正常显示
- ✅ 可以添加房间
- ✅ 可以添加租客
- ✅ 各个功能正常

---

## 常见问题

### Q: 部署失败怎么办？
**A:** 查看Render的Logs标签，检查错误信息。常见问题：
- requirements.txt路径错误 -> 检查Build Command
- Python版本问题 -> 使用Python 3.9+

### Q: 访问很慢？
**A:** 免费版15分钟无访问会休眠，首次访问需30秒唤醒。解决方案：
- 使用UptimeRobot等服务定时ping保持活跃
- 升级到付费版（$7/月）

### Q: 数据会丢失吗？
**A:** 
- 正常使用不会丢失
- 重新部署（修改代码后）会清空数据
- **建议定期备份数据库文件**

### Q: 如何备份数据？
**A:** 
1. 本地运行时，数据在 `rent_manager/database/rent_manager.db`
2. 复制该文件作为备份
3. 恢复时替换该文件即可

### Q: 别人能访问我的系统吗？
**A:** 
- 任何人知道URL都能访问（无登录验证）
- 建议：
  - 不要公开分享URL
  - 只给信任的人
  - 或考虑添加密码保护

---

## 更新代码

修改代码后重新部署：

```bash
# 1. 提交更改
git add .
git commit -m "更新说明"

# 2. 推送到GitHub
git push

# 3. Render会自动检测并重新部署
```

---

## 需要帮助？

- Render文档: https://render.com/docs
- 本项目Issues: 在GitHub仓库提Issue

---

**祝部署顺利！** 🎉
