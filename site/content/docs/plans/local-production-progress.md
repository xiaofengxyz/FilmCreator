---
title: "本地制片进度"
weight: 20
description: "阿里百炼配置、三集样片产出、文档补齐与验证任务的当前进度。"
---

> 本文属于“任务计划”文档，记录仍在推进中的执行状态。恢复入口以 `docs/TASK_PROGRESS_INDEX.md` 为准。

## 已完成

- 建立 `docs/TASK_PROGRESS_INDEX.md` 作为长任务恢复索引。
- 根项目新增阿里百炼 text / image / video Provider 能力。
- 根项目 SQLite 已写入百炼默认模型。
- Huobao Drama 已写入百炼 text / image / video AI service config。
- waoowaoo `filmcreator_demo` 已配置百炼文本、视频、TTS 模型。
- `qwen3.5-flash` 已完成真实百炼文本调用。
- `scripts/produce_midnight_orbit_videos.py` 已生成 3 集《午夜轨道》样片。
- 三集样片已挂载到根项目、Huobao 和 waoowaoo 数据。
- Huobao 静态 URL 已返回 `HTTP/1.1 200 OK` 与 `content-type: video/mp4`。

## 进行中

- 补齐仓库级、站点级和后端级文档。
- 运行 OpenAPI 同步、前端类型检查和最终后端测试。
- 创建安全 checkpoint commit。

## 当前风险

- `qwen3.6-flash` 当前受账号免费额度模式限制。
- 百炼真实视频任务需要可被云端拉取的公网参考图 URL；本地文件路径不能直接作为云端输入。
- `docs/GitHubProjects` 在本任务开始前已有未提交改动，后续处理必须避免误覆盖。

## 恢复命令

```bash
python3 scripts/produce_midnight_orbit_videos.py

cd backend
uv run pytest --capture=no tests/test_llm_manage.py tests/test_llm_api_responses.py tests/test_task_registry.py tests/core/integrations/test_video_adapters.py tests/core/integrations/test_video_capabilities.py tests/core/integrations/test_image_adapters.py tests/core/integrations/test_image_capabilities.py -q

cd ../front
pnpm run openapi:update
pnpm exec tsc --noEmit
```
