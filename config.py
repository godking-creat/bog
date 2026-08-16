"""博客配置文件"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # 密钥（生产环境请替换为随机字符串）
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # SQLite 数据库路径
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'blog.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # 博客基本信息
    BLOG_TITLE = "我的个人博客"
    BLOG_SUBTITLE = "记录生活与技术分享"
    BLOG_AUTHOR = "博主"

    # 分页
    POSTS_PER_PAGE = 5

    # 文章摘要长度
    SUMMARY_LENGTH = 150
