"""表单校验：注册、登录与失物招领信息发布。"""
import re
from datetime import datetime

from app import constants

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


ALLOWED_TIME_FORMATS = ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d")


def parse_event_time(text):
    """解析 datetime-local 或常见日期格式，非法时返回 None。"""
    text = (text or "").strip()
    for fmt in ALLOWED_TIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def validate_item(form, item_type):
    title = form.get("title", "").strip()
    category = form.get("category", "").strip()
    color = form.get("color", "").strip() or "其他"
    location = form.get("location", "").strip()
    event_time_raw = form.get("event_time", "").strip()
    description = form.get("description", "").strip()
    verify_question = form.get("verify_question", "").strip()
    verify_answer = form.get("verify_answer", "").strip()
    errors = {}
    if item_type not in ("lost", "found"):
        errors["type"] = "信息类型不合法"
    if not 2 <= len(title) <= 50:
        errors["title"] = "标题长度需为 2-50 个字符"
    if category not in constants.CATEGORIES:
        errors["category"] = "请选择有效的物品类别"
    if color not in constants.COLORS:
        errors["color"] = "请选择有效的颜色"
    if not 2 <= len(location) <= 40:
        errors["location"] = "地点长度需为 2-40 个字符"
    event_time = parse_event_time(event_time_raw)
    if event_time is None:
        errors["event_time"] = "请选择有效的日期时间"
    elif event_time > datetime.now().replace(microsecond=0):
        errors["event_time"] = "事件时间不能晚于当前时间"
    if not 5 <= len(description) <= 500:
        errors["description"] = "请详细描述物品特征（5-500 字）"
    if item_type == "found":
        if not verify_question:
            errors["verify_question"] = "招领信息必须设置防冒领验证问题"
        if not verify_answer:
            errors["verify_answer"] = "请设置验证问题的答案"
    elif verify_answer and not verify_question:
        errors["verify_question"] = "设置验证答案时请同时填写验证问题"
    data = {
        "title": title,
        "category": category,
        "color": color,
        "location": location,
        "event_time": event_time.strftime("%Y-%m-%d %H:%M") if event_time else "",
        "description": description,
        "verify_question": verify_question,
        "verify_answer": verify_answer,
    }
    return data, errors


def validate_claim(form):
    verify_input = form.get("verify_input", "").strip()
    message = form.get("message", "").strip()
    errors = {}
    if not verify_input:
        errors["verify_input"] = "请填写验证问题的答案"
    elif len(verify_input) > 100:
        errors["verify_input"] = "验证答案不能超过 100 个字符"
    if len(message) > 200:
        errors["message"] = "补充说明不能超过 200 个字符"
    return {"verify_input": verify_input, "message": message}, errors



def validate_profile(form):
    """校验个人资料表单：姓名必填，学号与手机号选填但需符合格式。"""
    real_name = form.get("real_name", "").strip()
    student_id = form.get("student_id", "").strip()
    phone = form.get("phone", "").strip()
    errors = {}
    if not real_name:
        errors["real_name"] = "请填写姓名或昵称"
    elif len(real_name) > 20:
        errors["real_name"] = "姓名或昵称不能超过 20 个字符"
    if student_id and not USERNAME_RE.match(student_id):
        errors["student_id"] = "学号格式不正确（4-20 位字母或数字）"
    if phone and not PHONE_RE.match(phone):
        errors["phone"] = "手机号格式不正确"
    return {"real_name": real_name, "student_id": student_id, "phone": phone}, errors
