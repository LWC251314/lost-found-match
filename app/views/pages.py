"""站点页面：使用帮助与 robots.txt 抓取规则。"""
from flask import Blueprint, make_response, render_template, request

bp = Blueprint("pages", __name__)


@bp.get("/about")
def about():
    """使用帮助页：功能说明、演示路径与常见问题。"""
    return render_template("pages/about.html", page_title="使用帮助")


@bp.get("/robots.txt")
def robots():
    """禁止搜索引擎抓取后台、接口与个人数据页面。"""
    lines = [
        "User-agent: *",
        "Disallow: /admin",
        "Disallow: /api/",
        "Disallow: /auth/",
        "Allow: /",
    ]
    response = make_response("\n".join(lines) + "\n")
    response.mimetype = "text/plain"
    return response
