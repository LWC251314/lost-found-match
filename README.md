# 校园失物招领智能匹配系统

B/S 架构课程设计项目（实验三 Web 综合实验）：面向校园场景的失物招领信息平台，核心特色是「失物招领智能匹配」。

## 技术栈

- 后端：Python 3.9+、Flask 3.x（Werkzeug + Jinja2）
- 数据库：SQLite（`sqlite3` 模块），数据访问层封装在 `app/db.py`
- 前端：原生 HTML / CSS / JavaScript，无外部 CDN 依赖

## 当前进度

- [x] 搭建项目目录与 Flask 应用工厂
- [x] 数据库设计：`users` / `items` / `matches` / `claims` 四张核心表
- [ ] 用户认证、信息发布、智能匹配、认领审核、管理后台

## 快速开始

```bash
python -m pip install -r requirements.txt   # 安装 Flask
python scripts/init_db.py                   # 初始化数据库表结构
python scripts/seed_data.py                 # 写入演示数据（可选）
python run.py
# 浏览器访问 http://127.0.0.1:5000
```

## 文档

- `docs/01-需求分析.md`：需求分析
- `docs/02-数据库设计.md`：数据库设计

## 目录结构

```
lost-found-match/
├── run.py                 # 启动入口
├── config.py              # 配置
├── requirements.txt       # 依赖（Flask 3.x）
├── app/                   # 业务应用
│   ├── __init__.py        # 应用工厂 create_app()
│   ├── db.py              # SQLite 访问层
│   ├── schema.sql         # 建表脚本
│   ├── constants.py       # 业务常量（类别、颜色、校园地点）
│   ├── views/             # 蓝图视图（控制器）
│   ├── templates/         # Jinja2 页面模板
│   └── static/            # 样式与脚本
├── scripts/               # 数据库初始化与演示数据脚本
├── docs/                  # 设计文档
└── tests/                 # 单元测试（后续补充）
```
