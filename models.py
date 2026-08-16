"""数据模型定义"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """管理员用户模型"""

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    posts = db.relationship("Post", backref="author", lazy="dynamic")
    comments = db.relationship("Comment", backref="author", lazy="dynamic")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Post(db.Model):
    """文章模型"""

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(300))
    body = db.Column(db.Text, nullable=False)
    body_html = db.Column(db.Text)
    category = db.Column(db.String(64), default="未分类")
    tags = db.Column(db.String(200))  # 逗号分隔的标签
    is_published = db.Column(db.Boolean, default=False)
    views = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))

    comments = db.relationship("Comment", backref="post", lazy="dynamic", cascade="all, delete-orphan")

    @property
    def summary(self):
        """生成文章摘要"""
        if self.subtitle:
            return self.subtitle
        text = self.body or ""
        return text[:150] + "..." if len(text) > 150 else text

    @property
    def tag_list(self):
        """返回标签列表"""
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    def __repr__(self):
        return f"<Post {self.id}: {self.title}>"


class Comment(db.Model):
    """评论模型"""

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    author_name = db.Column(db.String(64), nullable=False)
    is_approved = db.Column(db.Boolean, default=True)  # 简化：默认通过
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))  # nullable, 管理员回复

    def __repr__(self):
        return f"<Comment {self.id} on Post {self.post_id}>"
