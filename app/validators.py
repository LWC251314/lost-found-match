"""表单校验：注册与登录。"""
import re

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
PHONE_RE = re.compile(r"^1[3-9]\d{9}$")


def validate_register(form):
    username = form.get("username", "").strip()
    password = form.get("password", "")
    confirm = form.get("password2", "")
    real_name = form.get("real_name", "").strip()
    student_id = form.get("student_id", "").strip()
    phone = form.get("phone", "").strip()
    errors = {}
    if not USERNAME_RE.match(username):
        errors["username"] = "用户名需为 3-20 位字母、数字或下划线"
    if len(password) < 6:
        errors["password"] = "密码长度不能少于 6 位"
    elif password != confirm:
        errors["password2"] = "两次输入的密码不一致"
    if not real_name:
        errors["real_name"] = "请填写姓名或昵称"
    if student_id and not USERNAME_RE.match(student_id):
        errors["student_id"] = "学号格式不正确（4-20 位字母或数字）"
    if phone and not PHONE_RE.match(phone):
        errors["phone"] = "手机号格式不正确"
    data = {
        "username": username,
        "password": password,
        "real_name": real_name,
        "student_id": student_id,
        "phone": phone,
    }
    return data, errors


def validate_login(form):
    username = form.get("username", "").strip()
    password = form.get("password", "")
    errors = {}
    if not username:
        errors["username"] = "请输入用户名"
    if not password:
        errors["password"] = "请输入密码"
    return {"username": username, "password": password}, errors
