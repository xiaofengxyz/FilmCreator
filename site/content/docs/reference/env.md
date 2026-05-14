---
title: "环境变量"
weight: 1
description: "FilmCreator 当前环境变量职责、百炼配置来源与安全约束。"
---

本文属于“稳定参考资料”，只记录变量职责，不记录密钥明文。

## 前端变量

根前端 `front/.env` 当前提供百炼 OpenAI-compatible 地址与 API Key。该文件可被本地配置脚本读取，但不要把 Key 写入文档、日志或提交说明。

常用变量：

| 变量 | 说明 |
| --- | --- |
| `VITE_API_URL` | 百炼 OpenAI-compatible API 地址 |
| `VITE_API_KEY` | 百炼 API Key |

## 后端变量

根后端 `backend/.env` 由 `pydantic-settings` 加载。

常用变量：

| 变量 | 说明 |
| --- | --- |
| `DATABASE_URL` | 默认 SQLite：`sqlite+aiosqlite:///./jellyfish.db` |
| `CORS_ORIGINS` | 前端允许访问来源，逗号分隔或 JSON 数组 |
| `S3_ENDPOINT_URL` 等 | 对象存储配置；未配置时本地视频产物只写入数据库与文件路径 |

## 百炼默认模型写入

根项目可运行：

```bash
cd backend
uv run python scripts/configure_bailian_defaults.py --env .env --env ../front/.env --db jellyfish.db
```

脚本读取优先级包含：

- `BAILIAN_API_KEY`
- `ALIYUN_BAILIAN_API_KEY`
- `DASHSCOPE_API_KEY`
- `QWEN_API_KEY`
- `VITE_API_KEY`

脚本只输出 API Key 长度，不输出明文。

## 外部项目变量

Huobao Drama 使用 SQLite 和本地静态目录：

- 数据库：`external/huobao-drama/data/huobao_drama.db`
- 静态目录：`external/huobao-drama/data/static/`

waoowaoo 使用 Docker Compose 环境：

- App：Next.js
- MySQL：项目数据
- Redis：任务队列
- MinIO：对象存储

本地验证时如果访问 localhost 被代理拦截，使用：

```bash
curl --noproxy '*' http://127.0.0.1:18741/api/v1/health
```
