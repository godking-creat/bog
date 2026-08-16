"""
个人博客 Flask 应用
==================
功能：文章管理(CRUD)、分类/标签、评论、Markdown渲染、管理后台
启动：python app.py
访问：http://127.0.0.1:5000
"""

import re
import markdown as md
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, abort, Response
)
from flask_login import (
    LoginManager, login_user, logout_user, login_required, current_user
)
from flask_sqlalchemy import SQLAlchemy

from config import Config
from models import db, User, Post, Comment

# --------------------------------------------------------------------------- #
#  应用初始化
# --------------------------------------------------------------------------- #

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "login"
    login_manager.login_message = "请先登录管理员账号"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ----------------------------------------------------------------------- #
    #  Markdown 渲染
    # ----------------------------------------------------------------------- #

    def render_markdown(text):
        """将 Markdown 转换为安全 HTML"""
        extensions = ["codehilite", "fenced_code", "tables", "toc", "nl2br"]
        return md.markdown(text, extensions=extensions)

    # ----------------------------------------------------------------------- #
    #  上下文注入：模板中可直接使用
    # ----------------------------------------------------------------------- #

    @app.context_processor
    def inject_blog_info():
        return {
            "blog_title": Config.BLOG_TITLE,
            "blog_subtitle": Config.BLOG_SUBTITLE,
            "blog_author": Config.BLOG_AUTHOR,
            "current_year": datetime.now().year,
        }

    # ----------------------------------------------------------------------- #
    #  工具函数
    # ----------------------------------------------------------------------- #

    def slugify(text):
        """生成 URL slug"""
        slug = re.sub(r"[^\w\s-]", "", text.lower())
        slug = re.sub(r"[\s_-]+", "-", slug).strip("-")
        return slug or "untitled"

    # ----------------------------------------------------------------------- #
    #  路由：前台页面
    # ----------------------------------------------------------------------- #

    @app.route("/")
    def index():
        page = request.args.get("page", 1, type=int)
        category = request.args.get("category", None)
        tag = request.args.get("tag", None)

        query = Post.query.filter_by(is_published=True)
        if category:
            query = query.filter_by(category=category)
        if tag:
            query = query.filter(Post.tags.contains(tag))

        pagination = query.order_by(Post.created_at.desc()).paginate(
            page=page, per_page=Config.POSTS_PER_PAGE, error_out=False
        )
        return render_template("index.html", posts=pagination.items, pagination=pagination)

    @app.route("/post/<int:post_id>")
    def view_post(post_id):
        post = Post.query.get_or_404(post_id)
        if not post.is_published and not current_user.is_authenticated:
            abort(404)

        # 浏览量 +1
        post.views += 1
        db.session.commit()

        post_html = render_markdown(post.body)
        comments = post.comments.filter_by(is_approved=True).order_by(Comment.created_at.desc()).all()
        return render_template("post.html", post=post, post_html=post_html, comments=comments)

    @app.route("/post/<int:post_id>/comment", methods=["POST"])
    def add_comment(post_id):
        post = Post.query.get_or_404(post_id)
        name = request.form.get("name", "").strip()
        body = request.form.get("body", "").strip()

        if not name or not body:
            flash("昵称和评论内容不能为空", "error")
            return redirect(url_for("view_post", post_id=post_id))

        comment = Comment(
            body=body,
            author_name=name,
            post_id=post.id,
            user_id=current_user.id if current_user.is_authenticated else None,
        )
        db.session.add(comment)
        db.session.commit()
        flash("评论发表成功！", "success")
        return redirect(url_for("view_post", post_id=post_id))

    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.route("/search")
    def search():
        keyword = request.args.get("q", "").strip()
        if not keyword:
            return redirect(url_for("index"))
        results = Post.query.filter(
            Post.is_published == True,
            Post.title.contains(keyword) | Post.body.contains(keyword)
        ).order_by(Post.created_at.desc()).all()
        return render_template("index.html", posts=results, keyword=keyword, pagination=None)

    # ----------------------------------------------------------------------- #
    #  路由：RSS / Sitemap
    # ----------------------------------------------------------------------- #

    @app.route("/rss.xml")
    def rss():
        posts = Post.query.filter_by(is_published=True).order_by(Post.created_at.desc()).limit(20).all()
        xml = render_template("rss.xml", posts=posts)
        return Response(xml, mimetype="application/rss+xml")

    # ----------------------------------------------------------------------- #
    #  路由：管理后台
    # ----------------------------------------------------------------------- #

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("admin_dashboard"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                login_user(user)
                flash("登录成功！", "success")
                return redirect(url_for("admin_dashboard"))
            flash("用户名或密码错误", "error")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("已退出登录", "info")
        return redirect(url_for("index"))

    @app.route("/admin")
    @login_required
    def admin_dashboard():
        page = request.args.get("page", 1, type=int)
        pagination = Post.query.order_by(Post.created_at.desc()).paginate(
            page=page, per_page=10, error_out=False
        )
        return render_template("admin/dashboard.html", pagination=pagination)

    @app.route("/admin/post/new", methods=["GET", "POST"])
    @login_required
    def create_post():
        if request.method == "POST":
            post = Post(
                title=request.form.get("title", "").strip(),
                subtitle=request.form.get("subtitle", "").strip(),
                body=request.form.get("body", ""),
                category=request.form.get("category", "未分类").strip(),
                tags=request.form.get("tags", "").strip(),
                is_published=bool(request.form.get("publish")),
                user_id=current_user.id,
            )
            if not post.title or not post.body:
                flash("标题和正文不能为空", "error")
                return render_template("admin/edit.html", post=post)
            db.session.add(post)
            db.session.commit()
            flash("文章创建成功！", "success")
            return redirect(url_for("view_post", post_id=post.id))
        return render_template("admin/edit.html", post=None)

    @app.route("/admin/post/<int:post_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_post(post_id):
        post = Post.query.get_or_404(post_id)
        if request.method == "POST":
            post.title = request.form.get("title", "").strip()
            post.subtitle = request.form.get("subtitle", "").strip()
            post.body = request.form.get("body", "")
            post.category = request.form.get("category", "未分类").strip()
            post.tags = request.form.get("tags", "").strip()
            post.is_published = bool(request.form.get("publish"))
            db.session.commit()
            flash("文章更新成功！", "success")
            return redirect(url_for("view_post", post_id=post.id))
        return render_template("admin/edit.html", post=post)

    @app.route("/admin/post/<int:post_id>/delete", methods=["POST"])
    @login_required
    def delete_post(post_id):
        post = Post.query.get_or_404(post_id)
        db.session.delete(post)
        db.session.commit()
        flash("文章已删除", "info")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/comments")
    @login_required
    def admin_comments():
        page = request.args.get("page", 1, type=int)
        pagination = Comment.query.order_by(Comment.created_at.desc()).paginate(
            page=page, per_page=15, error_out=False
        )
        return render_template("admin/comments.html", pagination=pagination)

    @app.route("/admin/comment/<int:comment_id>/delete", methods=["POST"])
    @login_required
    def delete_comment(comment_id):
        comment = Comment.query.get_or_404(comment_id)
        post_id = comment.post_id
        db.session.delete(comment)
        db.session.commit()
        flash("评论已删除", "info")
        return redirect(url_for("view_post", post_id=post_id))

    # ----------------------------------------------------------------------- #
    #  错误页面
    # ----------------------------------------------------------------------- #

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        return render_template("500.html"), 500

    return app


# --------------------------------------------------------------------------- #
#  初始化数据库
# --------------------------------------------------------------------------- #

def init_db(app):
    """创建数据库表，并生成默认管理员账号"""
    with app.app_context():
        db.create_all()
        if User.query.filter_by(username="admin").first() is None:
            user = User(username="admin", display_name=Config.BLOG_AUTHOR)
            user.set_password("admin123")
            db.session.add(user)
            db.session.commit()
            print("[初始化] 已创建管理员账号 → 用户名: admin  密码: admin123")

        # 如果没有文章，插入示例文章
        if Post.query.count() == 0:
            sample = Post(
                title="欢迎来到我的博客",
                subtitle="这是第一篇测试文章",
                body=(
                    "## 你好！\n\n"
                    "欢迎来到我的个人博客。这是一篇 **Markdown** 示例文章。\n\n"
                    "### 功能列表\n\n"
                    "- 文章发布与管理\n"
                    "- Markdown 渲染\n"
                    "- 分类与标签\n"
                    "- 评论系统\n"
                    "- RSS 订阅\n"
                    "- 后台管理\n\n"
                    "```python\n"
                    "print('Hello, Blog!')\n"
                    "```\n\n"
                    "开始你的写作之旅吧！"
                ),
                category="随笔",
                tags="公告,入门",
                is_published=True,
                user_id=1,
            )
            db.session.add(sample)
            db.session.commit()
            print("[初始化] 已插入示例文章")


# --------------------------------------------------------------------------- #
#  入口
# --------------------------------------------------------------------------- #

app = create_app()

if __name__ == "__main__":
    init_db(app)
    print("博客启动中...")
    print("访问地址: http://127.0.0.1:5000")
    print("管理后台: http://127.0.0.1:5000/login")
    app.run(host="0.0.0.0", port=5000, debug=True)
