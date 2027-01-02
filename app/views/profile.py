"""个人中心视图：维护个人资料与修改登录密码。"""
from flask import Blueprint, flash, g, redirect, render_template, request
from app.db import get_db
from app.security import hash_password, login_required, verify_password
from app.validators import validate_profile

bp = Blueprint("profile", __name__)


def _render_profile(form=None, errors=None, pw_errors=None):
    """统一渲染个人中心页面，资料表单与密码表单的校验错误分开回填。"""
    return render_template(
        "auth/profile.html", page_title="个人中心",
        form=form or dict(g.user), errors=errors or {}, pw_errors=pw_errors or {},
    )


@bp.get("/auth/profile")
@login_required
def profile_page():
    return _render_profile()


@bp.post("/auth/profile")
@login_required
def profile_submit():
    data, errors = validate_profile(request.form)
    if not errors and data["student_id"]:
        occupied = get_db().query_one(
            "SELECT id FROM users WHERE student_id=? AND id<>?",
            (data["student_id"], g.user["id"]),
        )
        if occupied:
            errors["student_id"] = "该学号已被其他账号绑定"
    if errors:
        return _render_profile(form=data, errors=errors)
    get_db().execute(
        "UPDATE users SET real_name=?, student_id=?, phone=? WHERE id=?",
        (data["real_name"], data["student_id"], data["phone"], g.user["id"]),
    )
    flash("个人资料已更新", "success")
    return redirect("/auth/profile")


@bp.post("/auth/password")
@login_required
def password_submit():
    old_password = request.form.get("old_password", "")
    new_password = request.form.get("new_password", "")
    confirm = request.form.get("new_password2", "")
    row = get_db().query_one("SELECT password_hash FROM users WHERE id=?", (g.user["id"],))
    errors = {}
    if row is None or not verify_password(old_password, row["password_hash"]):
        errors["old_password"] = "当前密码不正确"
    if len(new_password) < 6:
        errors["new_password"] = "新密码长度不能少于 6 位"
    elif new_password == old_password:
        errors["new_password"] = "新密码不能与当前密码相同"
    elif new_password != confirm:
        errors["new_password2"] = "两次输入的新密码不一致"
    if errors:
        return _render_profile(pw_errors=errors)
    get_db().execute(
        "UPDATE users SET password_hash=? WHERE id=?",
        (hash_password(new_password), g.user["id"]),
    )
    flash("登录密码已修改，下次登录请使用新密码", "success")
    return redirect("/auth/profile")
