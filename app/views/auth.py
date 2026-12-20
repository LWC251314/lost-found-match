"""认证视图：注册、登录与退出。"""
from urllib.parse import quote

from flask import Blueprint, flash, g, redirect, render_template, request, session
from app.db import get_db, now_str
from app.security import hash_password, verify_password
from app.validators import validate_login, validate_register

def _safe_next(value):
    """仅允许站内相对路径跳转，防止开放重定向。"""
    value = (value or "").strip()
    if value.startswith("/") and not value.startswith("//"):
        return value
    return ""


bp = Blueprint("auth", __name__)


@bp.get("/auth/register")
def register_page():
    if g.user:
        return redirect("/")
    return render_template(
        "auth/register.html", page_title="用户注册",
        errors={}, form={}, next=_safe_next(request.args.get("next", "")),
    )


@bp.post("/auth/register")
def register_submit():
    form = request.form
    next_url = _safe_next(form.get("next", ""))
    data, errors = validate_register(form)
    db = get_db()
    if not errors:
        exists = db.query_one("SELECT id FROM users WHERE username=?", (data["username"],))
        if exists:
            errors["username"] = "该用户名已被注册"
    if errors:
        return render_template(
            "auth/register.html", page_title="用户注册",
            errors=errors, form=data, next=next_url,
        )
    user_id = db.execute(
        """INSERT INTO users (username, password_hash, real_name, student_id, phone, role, created_at)
           VALUES (?,?,?,?,?,?,?)""",
        (
            data["username"], hash_password(data["password"]), data["real_name"],
            data["student_id"], data["phone"], "user", now_str(),
        ),
    )
    session["user_id"] = user_id
    flash("注册成功，欢迎加入校园失物招领平台！", "success")
    return redirect(next_url or "/")


@bp.get("/auth/login")
def login_page():
    if g.user:
        return redirect("/")
    return render_template(
        "auth/login.html", page_title="用户登录",
        errors={}, form={}, next=_safe_next(request.args.get("next", "")),
    )


@bp.post("/auth/login")
def login_submit():
    form = request.form
    next_url = _safe_next(form.get("next", ""))
    data, errors = validate_login(form)
    user = None
    if not errors:
        user = get_db().query_one("SELECT * FROM users WHERE username=?", (data["username"],))
        if user is None or not verify_password(data["password"], user["password_hash"]):
            errors["password"] = "用户名或密码错误"
    if errors:
        return render_template(
            "auth/login.html", page_title="用户登录",
            errors=errors, form=data, next=next_url,
        )
    session["user_id"] = user["id"]
    flash("欢迎回来，%s！" % (user["real_name"] or user["username"]), "success")
    return redirect(next_url or "/")


@bp.get("/auth/logout")
def logout():
    session.pop("user_id", None)
    flash("您已安全退出", "info")
    return redirect("/")
