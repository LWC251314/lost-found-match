# 校园失物招领智能匹配系统

B/S 架构课程设计项目（实验三 Web 综合实验）：面向校园场景的失物招领信息平台，核心特色是「失物招领智能匹配」。

## 技术栈

- 后端：Python 3.9+、Flask 3.x（WSGI 服务器 Werkzeug、模板引擎 Jinja2）
- 数据库：SQLite（`sqlite3` 模块）
- 前端：原生 HTML / CSS / JavaScript（Jinja2 模板继承），无外部 CDN 依赖

## 当前进度

- [x] 搭建项目目录、Flask 应用工厂与蓝图结构（首页蓝图）
- [x] 首页静态展示
- [ ] 数据库与数据访问层
- [ ] 用户认证、信息发布、智能匹配、认领审核、管理后台

## 运行方式

```bash
python -m pip install -r requirements.txt   # 安装 Flask
python run.py
# 浏览器访问 http://127.0.0.1:5000
```

## 目录结构

```
lost-found-match/
├── run.py                 # 启动入口
├── config.py              # 配置
├── requirements.txt       # 依赖（Flask 3.x）
├── app/                   # 业务应用（应用工厂、蓝图视图、模板、静态资源）
├── docs/                  # 设计文档
└── tests/                 # 单元测试（后续补充）
```
