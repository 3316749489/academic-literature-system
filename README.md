# Academic Literature System

一站式学术文献智能管理系统 — AI 驱动的文献管理、知识图谱与 RAG 问答系统。

## 技术栈

- **后端**: Python FastAPI + LlamaIndex + LanceDB + SQLite
- **前端**: React 18 + TypeScript + Vite 5 + Ant Design 5
- **PDF 解析**: IBM Docling + PyMuPDF
- **知识图谱**: NetworkX + @antv/g6

## 快速启动

### 后端

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

## 项目结构

```
backend/
  app/
    main.py          # FastAPI 应用入口
    core/config.py   # 全局配置
    api/routes/      # API 路由
    services/        # 业务逻辑层
    models/schemas.py # Pydantic 数据模型
    db/              # 数据库连接层
frontend/
  src/
    components/      # UI 组件
    pages/           # 页面
    stores/          # Zustand 状态
    api/             # API 调用层
```
