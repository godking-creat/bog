# 个人博客 (Flask)

基于 Flask 框架的轻量级个人博客系统。

## 功能

- 文章发布、编辑、删除（Markdown 渲染）
- 分类与标签
- 评论系统
- 文章搜索
- RSS 订阅
- 管理后台（登录认证）
- 响应式设计

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动
python app.py

# 3. 访问
# 博客首页：http://127.0.0.1:5000
# 管理后台：http://127.0.0.1:5000/login
```

## 默认管理员

- 用户名：`admin`
- 密码：`admin123`
- **上线前务必修改密码**

## 项目结构

```
blog/
├── app.py              # 主应用（路由 + 逻辑）
├── config.py           # 配置
├── models.py           # 数据模型
├── requirements.txt    # 依赖
├── static/
│   └── style.css       # 样式
└── templates/
    ├── base.html       # 基础模板
    ├── index.html      # 首页
    ├── post.html       # 文章详情
    ├── about.html      # 关于
    ├── login.html      # 登录
    ├── 404.html        # 404
    ├── 500.html        # 500
    ├── rss.xml         # RSS
    └── admin/
        ├── dashboard.html   # 后台首页
        ├── edit.html        # 编辑文章
        └── comments.html   # 评论管理
```

## 自定义配置

编辑 `config.py` 修改博客标题、副标题、作者名、每页文章数等。
