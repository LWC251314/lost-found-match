"""认证与权限控制：PBKDF2 密码哈希与登录校验装饰器。"""
import functools
import hashlib
import hmac
import secrets
from urllib.parse import quote

from flask import flash, g, redirect, request

HASH_ITERATIONS = 60000


def hash_password(password, salt=None):
    """使用 PBKDF2-HMAC-SHA256 生成带随机盐的密码摘要。"""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), HASH_ITERATIONS
    )
    return "pbkdf2_sha256$%d$%s$%s" % (HASH_ITERATIONS, salt, digest.hex())


def verify_password(password, stored):
    """校验明文密码与存储的摘要是否匹配，采用恒定时间比较。"""
    try:
        algorithm, iterations, salt, expected = str(stored).split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False


def login_required(view):
    """要求登录：未登录时跳转到登录页并记录 next 参数。"""

    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            if request.method == "GET":
                return redirect("/auth/login?next=" + quote(request.path, safe="/"))
            return redirect("/auth/login")
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    """要求管理员角色：未登录跳转登录页，已登录但非管理员跳回首页。"""

    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            return redirect("/auth/login")
        if g.user["role"] != "admin":
            flash("无权限访问管理后台", "error")
            return redirect("/")
        return view(*args, **kwargs)

    return wrapper
