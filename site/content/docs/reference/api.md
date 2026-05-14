---
title: "接口说明"
weight: 2
description: "FilmCreator 当前真实生效的 API 分组、生成客户端与外部项目接口入口。"
---

本文属于“稳定参考资料”，记录当前可用接口入口。接口字段以运行时 OpenAPI 为准。

## 根项目 FastAPI

根后端默认前缀为 `/api/v1`，响应壳统一为 `{ code, message, data, meta }`。

| 分组 | 路径 | 说明 |
| --- | --- | --- |
| 健康检查 | `/health`, `/api/v1/health` | 服务存活检查 |
| OpenAPI | `/openapi.json`, `/docs`, `/redoc` | 机器可读接口与 Swagger / ReDoc |
| LLM | `/api/v1/llm/*` | Provider、Model、默认模型、视频生成选项 |
| Studio | `/api/v1/studio/*` | 项目、章节、镜头、实体、文件、提示词、时间线 |
| Film | `/api/v1/film/*` | 图片任务、视频任务、任务状态 |
| Script Processing | `/api/v1/script-processing/*` | 剧本处理 Agent 能力入口 |

前端调用后端接口必须使用 OpenAPI generated client。接口变更后运行：

```bash
cd front
pnpm run openapi:update
```

## Huobao Drama

本地验证端口：`18741`。

| 路径 | 说明 |
| --- | --- |
| `/api/v1/health` | 健康检查 |
| `/api/v1/ai-configs` | AI 服务配置 |
| `/api/v1/dramas` | 剧集项目 |
| `/api/v1/episodes` | 分集 |
| `/api/v1/storyboards` | 分镜 |
| `/api/v1/compose/storyboards/:id/compose` | 单镜头 ffmpeg 合成 |
| `/api/v1/compose/episodes/:id/compose-all` | 批量合成 |
| `/api/v1/merge/episodes/:id/merge` | 分集合并与状态查询 |
| `/static/*` | 本地静态素材与视频产物 |

## waoowaoo

本地验证端口：

- App：`18751`
- Bull Board：`18752`
- MySQL：`18753`
- Redis：`18754`
- MinIO：`18755` / `18756`

本次《午夜轨道》本地样片通过 Huobao 静态 HTTP URL 写入 `novel_promotion_panels.videoUrl` 与 `video_editor_projects.outputUrl`，无需额外写入 MinIO 对象。
