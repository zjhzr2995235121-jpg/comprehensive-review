# 地理科学学院综合测评平台
# 开发者：张家豪，李孜旋
> 南京师范大学地理科学学院 · 学生综合测评管理原型系统  
> 依据 2024 级综测细则，覆盖加分申报、审核、统计排行与管理员自然语言查库。

---

## 目录

- [项目简介](#项目简介)
- [功能概览](#功能概览)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [环境要求](#环境要求)
- [快速开始](#快速开始)
- [环境变量说明](#环境变量说明)
- [演示账号](#演示账号)
- [前端页面](#前端页面)
- [综测计分规则](#综测计分规则)
- [API 接口概览](#api-接口概览)
- [自然语言查库（NL→SQL）](#自然语言查库nlsql)
- [常用脚本](#常用脚本)
- [常见问题](#常见问题)

---

## 项目简介

本系统为课程作业级 **Web 原型**，面向学院综合测评业务，分为 **学生端** 与 **管理员端**：

| 角色 | 主要能力 |
|------|----------|
| **学生** | 按学期与加分项提交申报材料、上传凭证、查看个人得分与明细 |
| **管理员** | 审核申报、维护加分项、录入学分绩、查看排行榜、自然语言查库 |

后端提供 REST API + JWT 鉴权；前端为单页应用，管理员端集成 **可拖动浮动查库窗口**。

---

## 功能概览

### 学生端

- 浏览四大模块下的加分项类目（含等级与分值说明）
- 按学期提交加分/减分申报，上传证明材料
- 查看本人申报记录及审核状态
- 查看本学期综测总分与各模块得分明细

### 管理员端

- **审核中心**：待审列表，通过 / 驳回并填写意见
- **综测排行榜**：按学期、按专业分组展示加权总分
- **加分项管理**：维护类目名称、等级分值、上限等
- **学分绩录入**：维护专业学习模块所需的 GPA 数据
- **自然语言查库**：右下角浮动窗口，中文提问 → 自动生成 SQL → 执行查询 → 大模型总结为中文回答

---

## 技术栈

| 层级 | 技术 |
|------|------|
| **后端** | Python 3 · FastAPI · Uvicorn |
| **数据库** | PostgreSQL · psycopg2（手写 SQL，非 ORM） |
| **鉴权** | JWT（python-jose）· bcrypt 密码哈希 |
| **大模型** | OpenAI 兼容 Chat Completions（`openai` SDK） |
| **前端** | Vue 3 · Vite · TypeScript · Element Plus · Axios |

---

## 项目结构

```
work7/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── main.py             # FastAPI 入口、CORS、静态文件 /uploads
│   │   ├── api/routes/         # auth / student / admin / stats / nl_query
│   │   ├── core/               # config.py、security.py
│   │   ├── db/                 # 数据库连接与建表
│   │   ├── models/             # dataclass 领域模型
│   │   ├── schemas/            # Pydantic 请求/响应模型
│   │   ├── services/           # 算分、NL→SQL 等业务逻辑
│   │   └── seed.py             # 种子数据（模块、类目、演示用户）
│   ├── alembic/versions/
│   │   └── 0001_init_tables.sql   # 建表 DDL
│   ├── scripts/                # init_db、reset_db、smoke_test 等
│   ├── uploads/proofs/         # 学生上传的证明材料
│   ├── requirements.txt
│   └── .env                    # 本地配置（勿提交 Git）
│
├── frontend/                   # 前端 SPA
│   └── src/
│       ├── views/              # 登录、学生端、管理员各页面
│       ├── components/         # AdminNlQueryFloat 浮动查库窗口
│       ├── api/                # HTTP 封装
│       └── router/             # 路由与登录守卫
│
├── start-backend.ps1           # Windows 一键启动后端（自动 cd backend）
└── README.md
```

---

## 环境要求

- **Python** 3.10+（已在 3.13 下验证）
- **Node.js** 18+ 与 npm
- **PostgreSQL** 可访问实例（本地或远程）
- （可选）OpenAI 或 **阿里云 DashScope 等兼容网关** 的 API Key，用于自然语言查库

---

## 快速开始

### 1. 准备数据库

在 PostgreSQL 中创建数据库（名称自定，与 `.env` 中一致），例如：

```sql
CREATE DATABASE student_eval;
```

### 2. 配置后端环境变量

在 `backend/` 下创建或编辑 `.env`：

```env
DATABASE_URL=postgresql://用户名:密码@主机:5432/数据库名
JWT_SECRET_KEY=请替换为随机长字符串
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=120

# 以下为自然语言查库（可选）
LLM_API_KEY=sk-你的密钥
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus-2025-07-28
```

> **注意**：`.env` 含敏感信息，请勿提交到版本库。

### 3. 安装依赖并初始化数据库

```bash
cd backend
pip install -r requirements.txt
python -m scripts.init_db
```

`init_db` 会执行 DDL 建表并写入种子数据（四大模块、加分项、演示账号等）。

### 4. 启动后端

**必须在 `backend` 目录下启动**，否则会出现 `ModuleNotFoundError: No module named 'app'`。

```bash
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Windows 也可在项目根目录执行：

```powershell
.\start-backend.ps1
```

启动成功后：

- API 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev
```

浏览器访问：<http://127.0.0.1:5173>

---

## 环境变量说明

### 必填

| 变量 | 说明 |
|------|------|
| `DATABASE_URL` | PostgreSQL 连接串，如 `postgresql://user:pass@host:5432/dbname` |
| `JWT_SECRET_KEY` | JWT 签名密钥，生产环境请使用足够长的随机值 |

### 可选（有默认值）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `JWT_ALGORITHM` | `HS256` | JWT 算法 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `120` | Token 有效期（分钟） |

### 自然语言查库（可选）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `LLM_API_KEY` | 空 | **未配置时查库功能返回 503** |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI 兼容接口地址 |
| `LLM_MODEL` | `gpt-4o-mini` | 模型名称，需与网关一致 |
| `NL_SQL_MAX_ROWS` | `500` | 单次查询结果行数上限 |
| `NL_SQL_STATEMENT_TIMEOUT_MS` | `10000` | SQL 执行超时（毫秒） |

**DashScope 示例**（通义千问 OpenAI 兼容模式）：

```env
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus-2025-07-28
```

修改 `.env` 后需 **重启后端** 才能生效。

---

## 演示账号

| 角色 | 账号 | 密码 | 说明 |
|------|------|------|------|
| 管理员 | `admin` | `admin123` | 进入审核中心，可使用浮动查库 |
| 学生 | `20250001` | `student123` | 演示学生，不参与学期排行榜 |

登录页也支持 **学生自助注册**（学号 + 姓名 + 班级 + 专业）。

---

## 前端页面

| 路径 | 页面 | 说明 |
|------|------|------|
| `/login` | 登录 / 注册 | 入口页 |
| `/student` | 学生工作台 | 申报、查看记录与得分 |
| `/admin/review` | 审核中心 | 管理员默认首页 |
| `/admin/stats` | 综测排行榜 | 按学期、专业展示 |
| `/admin/categories` | 加分项管理 | 维护类目与分值 |
| `/admin/gpa` | 学分绩录入 | 专业学习模块数据 |

### 浮动查库窗口

管理员登录后，在任意 `/admin/*` 页面右下角会出现 **「问 · 查库」** 按钮：

- 点击打开可 **拖动** 的浮窗
- 输入中文问题 → 点击「查询」
- 展示大模型根据查询结果生成的 **中文回答**（非原始表格）
- 支持「清空 / 收起 / 关闭」

---

## 综测计分规则

依据 2024 级细则，四大模块加权：

```
总分 = 思想品德 × 10% + 专业学习 × 70% + 身心素质 × 5% + 能力素质 × 15%
```

| 模块 | 权重 | 说明 |
|------|------|------|
| 思想品德 | 10% | 基础分 80，表彰/活动加分，违纪扣分，封顶 100 |
| 专业学习 | 70% | 由 `student_gpa_records` 中的平均学分绩换算 |
| 身心素质 | 5% | 体育、心理、日常锻炼等申报项 |
| 能力素质 | 15% | 创新、审美、劳动、社会工作等申报项 |

专业学习五级制换算参考：优 95 / 良 85 / 中 75 / 及格 65 / 不及格 50。

仅 **审核通过** 的申报计入得分；排行榜按专业分组，演示账号不参与排名。

---

## API 接口概览

完整文档见 Swagger：<http://127.0.0.1:8000/docs>  
除登录/注册外，请求头需携带：`Authorization: Bearer <token>`

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/auth/login` | 登录，返回 JWT |
| POST | `/auth/register` | 学生注册 |

### 学生

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/student/terms` | 学期列表 |
| GET | `/student/categories` | 加分项列表 |
| GET | `/student/category-tree` | 模块树形结构 |
| POST | `/student/submissions` | 提交申报 |
| POST | `/student/upload-proof` | 上传证明材料 |
| GET | `/student/submissions` | 我的申报记录 |

### 管理员

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/admin/terms` | 学期列表 |
| GET | `/admin/reviews/pending` | 待审核申报 |
| POST | `/admin/reviews/{submission_id}` | 审核（通过/驳回） |
| GET | `/admin/categories` | 加分项列表 |
| PUT | `/admin/categories/{category_id}` | 更新加分项 |
| GET | `/admin/students` | 学生列表 |
| POST | `/admin/gpa` | 录入/更新学分绩 |
| GET | `/admin/gpa/{term_id}` | 某学期 GPA 列表 |
| POST | `/admin/nl-query` | 自然语言查库 |

### 统计

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/stats/my/{term_id}` | 学生本人本学期总分 |
| GET | `/stats/my/{term_id}/breakdown` | 学生本人模块明细 |
| GET | `/stats/term/{term_id}/leaderboard` | 学期排行榜 |
| GET | `/stats/admin/{student_id}/{term_id}/breakdown` | 管理员查看某生明细 |

---

## 自然语言查库（NL→SQL）

> 仅 **管理员** 可用；需配置 `LLM_API_KEY`。

### 处理流程

```
用户中文问题
    │
    ▼
① 大模型生成只读 SELECT（依据 DDL 与枚举提示）
    │
    ▼
服务端校验（单条 SELECT、禁止写操作、LIMIT 上限）
    │
    ▼
PostgreSQL 执行查询
    │
    ▼
② 大模型将「问题 + 查询结果」总结为中文 answer
    │
    ▼
前端浮窗展示 answer
```

### 接口示例

```http
POST /admin/nl-query
Authorization: Bearer <管理员 token>
Content-Type: application/json

{
  "question": "本学期待审核的申报有多少条？",
  "dry_run": false
}
```

**响应字段（节选）**：

| 字段 | 说明 |
|------|------|
| `generated_sql` | 模型原始 SQL |
| `validated_sql` | 校验通过的内层 SQL |
| `executed_sql` | 实际执行 SQL（含 LIMIT 包装） |
| `columns` / `rows` / `row_count` | 查询结果 |
| `answer` | **面向用户的中文回答**（前端浮窗主要展示此项） |

`dry_run: true` 时只生成 SQL，不执行、不生成 `answer`。

### 安全说明

- 仅允许 **单条只读 SELECT**（含 `WITH … SELECT`）
- 外层强制 `LIMIT` 与语句超时
- 模型仍可能生成错误或低效 SQL；**生产环境建议使用只读数据库账号**，并谨慎开放该接口

---

## 常用脚本

在 `backend/` 目录下执行：

| 命令 | 说明 |
|------|------|
| `python -m scripts.init_db` | 建表 + 种子数据 |
| `python -m scripts.reset_db` | 重置数据库（慎用） |
| `python -m scripts.smoke_test` | 冒烟测试 |
| `python -m scripts.check_data` | 检查数据 |
| `python -m scripts.verify_gpa` | 校验 GPA 相关数据 |

---

## 常见问题

### `ModuleNotFoundError: No module named 'app'`

在 **项目根目录** `work7` 启动了 uvicorn。请先进入 `backend` 再启动，或使用 `start-backend.ps1`。

### `NL→SQL 未启用：请配置 LLM_API_KEY`

`backend/.env` 中 `LLM_API_KEY` 为空，或未重启后端。填好 Key 与 `LLM_BASE_URL`、`LLM_MODEL` 后重启。

### `OpenAI 请求失败`

Key、Base URL、模型名须来自 **同一平台**；检查余额、网络与模型权限。

### 查库回答不完整（如比较两人只返回一人）

可能原因：① SQL 只查了一行；② 库中缺少某人的 GPA/记录。可在 Swagger 中用 `dry_run: true` 查看生成的 SQL，或在数据库中核对数据。

### `init_db` 连接失败

核对 `DATABASE_URL` 中的主机、端口、用户名、密码、库名是否与 PostgreSQL 一致。

### 前端无法访问后端

确认后端运行在 `http://127.0.0.1:8000`；前端 API 基地址见 `frontend/src/api/http.ts`。

---

