# 四层工作记录系统

一个基于「可追溯、可汇报、可交接、可复盘」原则构建的企业级工作记录系统。

## 核心理念

```
记录 ≠ 写作文，而是留下"未来有用的信息"

做了什么 → 产出是什么 → 下一步是什么 → 风险是什么
```

## 系统特点

- **可追溯**: 我什么时候做了什么？
- **可汇报**: 周报/月报/项目总结能快速生成
- **可复盘**: 哪些事耗时？哪些低效？
- **可协作**: 别人能看懂、能接手
- **低负担**: 每天只需 5-10 分钟

## 四层架构

1. **每日记录 (Daily Log)** - 最小颗粒，抓事实、时间、产出
2. **任务 (Task)** - 可执行单元，有状态与截止
3. **项目 (Project)** - 里程碑、关键决策、交付物
4. **知识沉淀 (Knowledge)** - 方法、模板、复用材料、决策记录

## 技术栈

### 后端
- **框架**: FastAPI (Python 3.11+)
- **数据库**: PostgreSQL 15
- **缓存**: Redis 7
- **ORM**: SQLAlchemy 2.0
- **认证**: JWT

### 前端
- **框架**: React 18 + TypeScript
- **UI**: Ant Design 5
- **状态管理**: Redux Toolkit
- **图表**: ECharts

## 快速开始

### 使用 Docker (推荐)

```bash
# 克隆项目
git clone <repository-url>
cd work-log-system

# 启动所有服务
docker-compose up -d

# 访问
# 前端: http://localhost
# API文档: http://localhost:8000/docs
```

### 本地开发

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 复制环境变量文件
cp env.example .env
# 编辑 .env 配置数据库连接等

# 运行数据库迁移
alembic upgrade head

# 启动服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 访问 http://localhost:5173
```

## 主要功能

### 📝 每日记录
- 快捷记录（5分钟完成）
- 状态追踪（完成/进行中/阻塞）
- 产出链接管理
- 工时统计
- 标签分类

### 📋 任务管理
- 看板视图
- 优先级管理（P0/P1/P2）
- 验收标准
- 进度追踪

### 📁 项目管理
- 里程碑管理
- 交付物清单
- 风险管理
- 项目复盘

### 📊 报告中心
- **周报**: 从日报自动汇总
- **月报**: 从周报汇总
- **季报/年报**: 逐级汇总
- 一键导出 PDF/Markdown

### 📚 知识库
- 决策记录
- 最佳实践
- 问题方案
- 模板库

### 📈 统计分析
- 工时分布
- 效率分析
- 周对比
- 趋势图表

## API 文档

启动后端服务后访问:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 目录结构

```
work-log-system/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API路由
│   │   ├── core/            # 核心配置
│   │   ├── models/          # 数据模型
│   │   ├── schemas/         # Pydantic验证
│   │   └── services/        # 业务逻辑
│   ├── alembic/             # 数据库迁移
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/           # 页面组件
│   │   ├── components/      # 通用组件
│   │   ├── store/           # Redux状态
│   │   └── services/        # API服务
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 使用流程

### 每天 (5-10 分钟)
1. 下班前记录: 完成/进行中/阻塞/明日计划
2. 会议后 10 分钟内补"结论+行动项"

### 每周 (15-20 分钟)
1. 查看自动生成的周报草稿
2. 补充下周计划和风险说明
3. 提交周报

### 每月 (30 分钟)
1. 查看月报汇总
2. 分析耗时和阻塞情况
3. 总结改进点

## License

MIT

