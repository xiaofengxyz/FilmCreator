# FilmCreator 功能与工作流

更新时间：2026-05-15

## 当前能做什么

- 管理短剧项目、章节、镜头、资产、文件和时间线。
- 从剧本文本中拆分章节、提取分镜、抽取角色 / 场景 / 道具 / 服装候选。
- 管理 LLM Provider、模型与默认模型设置。
- 基于默认图片 / 视频模型创建异步生成任务。
- 跟踪通用任务状态、进度、结果、失败原因与取消请求。
- 使用 ffmpeg 对视频、字幕、TTS 音频做本地合成与拼接。
- 生成 OpenAPI 文档并同步前端 generated client。
- 通过 Hugo `site` 文档站沉淀架构、指南、参考与计划。

## 标准主流程

1. 创建项目和章节。
2. 导入或填写小说 / 剧本文本。
3. 执行章节拆分与分镜提取。
4. 在分镜编辑页确认资产、对白和基础信息。
5. 将镜头推进到 `ready`。
6. 在分镜工作室补齐关键帧、参考图、视频参数与视频准备度。
7. 选择默认视频模型并发起视频生成任务。
8. 下载或挂载生成视频，进入时间线 / 合成阶段。

## 当前示例项目：午夜轨道

示例素材位于 `docs/demo-assets/midnight-orbit/`：

- `novel.md`：案例小说正文。
- `storyboard.md`：案例分镜。
- `assets/images/`：图片素材。
- `assets/videos/`：视频素材。
- `output/videos/`：本次 ffmpeg 生成的 3 集竖屏成片。

本次执行已把 3 集成片写入：

- 根 Jellyfish：`projects / chapters / shots / files / timeline_clips`
- Huobao Drama：`episodes / storyboards / video_merges`
- waoowaoo：`novel_promotion_episodes / video_editor_projects / novel_promotion_panels`

## 关键状态语义

- `shot.status = pending`：仍有提取确认工作未完成。
- `shot.status = ready`：信息提取确认已完成，可进入生成准备。
- 运行中状态不写入 `shot.status`，而来自任务系统与 runtime summary。
- `video-readiness` 独立表示是否具备视频生成条件，不等同于 `shot.status = ready`。

## 运行与验证命令

```bash
# 配置根项目百炼默认模型
cd backend
uv run python scripts/configure_bailian_defaults.py --env .env --env ../front/.env --db jellyfish.db

# 生成《午夜轨道》3 集本地样片并挂载到三套项目
cd ..
python3 scripts/produce_midnight_orbit_videos.py

# 后端定向测试
cd backend
uv run pytest --capture=no tests/test_llm_manage.py tests/test_llm_api_responses.py tests/test_task_registry.py tests/core/integrations/test_video_adapters.py tests/core/integrations/test_video_capabilities.py tests/core/integrations/test_image_adapters.py tests/core/integrations/test_image_capabilities.py -q

# 前端类型检查
cd ../front
pnpm exec tsc --noEmit
```
