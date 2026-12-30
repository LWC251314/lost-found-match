# 校园失物招领智能匹配系统

B/S 架构课程设计项目（实验三 Web 综合实验）：面向校园场景的失物招领信息平台。系统在发布寻物启事/招领信息后，自动基于**文本相似度、类别、颜色、地点、时间衰减**五维特征计算匹配度，并将匹配线索持久化，辅助失主与拾得者快速建立联系。

## 功能特性

- 用户注册、登录、退出（PBKDF2 密码哈希 + Flask 签名 Session 会话）
- 失物/招领信息发布、图片上传、关键词搜索、类别/类型筛选、分页
- 智能匹配引擎 v2：多特征加权评分 + 可解释匹配理由
- 发布即匹配、详情页匹配推荐、个人「智能匹配中心」
- 认领申请、防冒领验证问题、物主审核（通过/驳回）、物品状态流转
- 管理后台：统计看板、用户管理、物品管理、认领审核

## 快速开始

```bash
python -m pip install -r requirements.txt   # 安装 Flask 3.x
python scripts/seed_data.py   # 初始化数据库并写入演示数据（含默认账号）
python run.py                 # 启动服务：http://127.0.0.1:5000

# 运行单元测试（6 个测试文件、55 个用例）
python -m unittest discover -s tests -v
```

默认账号：

| 角色 | 用户名 | 密码 | 说明 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `admin123` | 可访问 `/admin` 管理后台 |
| 普通用户 | `demo` | `123456` | 已发布多条信息，含匹配线索与待审核认领 |
| 普通用户 | `lisi` / `wangwu` / `zhaoliu` / `sunqi` | `123456` | 演示数据用户 |

## 目录结构

```
lost-found-match/
├── run.py                 # 启动入口
├── config.py              # 配置（支持环境变量覆盖）
├── requirements.txt       # 依赖清单：Flask 3.x
├── app/
│   ├── __init__.py        # 应用工厂 create_app()
│   ├── db.py              # SQLite 访问层
│   ├── schema.sql         # 数据库结构
│   ├── constants.py       # 类别、颜色、校园地点词典与相似度函数
│   ├── security.py        # 密码哈希、登录/管理员装饰器
│   ├── validators.py      # 表单校验
│   ├── helpers.py         # 模板辅助函数
│   ├── services/          # 分词、匹配算法、匹配服务、认领服务、统计服务
│   ├── views/             # 蓝图视图（main / auth / items / matches / claims / admin）
│   ├── templates/         # Jinja2 页面模板
│   └── static/            # CSS / JS / 上传目录
├── scripts/               # 数据库初始化、演示数据、匹配算法演示脚本
├── docs/                  # 需求、数据库、算法与课程设计文档
└── tests/                 # 单元测试（6 个文件、55 个用例）
```

## 页面路由

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 首页（平台数据、最新信息、高匹配线索） |
| GET/POST | `/auth/register`、`/auth/login` | 注册 / 登录 |
| GET | `/auth/logout` | 退出登录 |
| GET | `/items` | 信息大厅（`type` / `category` / `q` / `page`） |
| GET/POST | `/items/new` | 发布寻物启事或招领信息 |
| GET | `/items/<int:id>` | 信息详情（匹配推荐、认领入口） |
| GET | `/my/items` | 我的发布 |
| GET | `/matches` | 智能匹配中心 |
| POST | `/matches/refresh` | 重新计算我的匹配 |
| POST | `/items/<int:id>/claims` | 提交认领申请 |
| GET | `/claims/my`、`/claims/received` | 我的认领 / 收到的认领申请 |
| POST | `/claims/<int:id>/review` | 审核认领申请 |
| GET | `/admin`、`/admin/users`、`/admin/items`、`/admin/claims` | 管理后台 |
