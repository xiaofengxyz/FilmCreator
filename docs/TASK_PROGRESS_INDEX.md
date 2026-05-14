# FilmCreator 任务进度索引

更新时间：2026-05-15  
执行范围：阿里百炼模型配置、真实视频产出验证、项目文档补齐、运行测试与恢复记录。

## 任务目标

1. 使用 `.env` 中的真实配置接入阿里百炼，并让本地项目优先使用百炼文本模型。
2. 运行 Jellyfish / Huobao Drama / waoowaoo 相关本地项目，验证服务健康状态。
3. 在具备真实 API Key 与视频供应商能力时，触发真实视频生成；若外部供应商或配置仍阻塞，则用 `ffmpeg` 产出可验证的本地视频并记录阻塞原因。
4. 补齐项目架构、功能、接口、Agents 与进度文档，让 AI 接手时能快速理解项目定位、能力边界和下一步。
5. 每个主要阶段后更新本索引，避免上下文压缩或会话中断导致任务状态丢失。

## 执行计划

| 序号 | 任务 | 状态 | 恢复说明 |
| --- | --- | --- | --- |
| 1 | 盘点仓库结构、标准文档、环境变量、git 状态 | 已完成 | 已读取根 `AGENTS.md`、外部 `standards`、主要后端/前端入口与 `docs/GitHubProjects`。 |
| 2 | 建立进度索引 | 进行中 | 当前文件即恢复入口，后续每个阶段都会更新。 |
| 3 | 接入并验证阿里百炼模型配置 | 已完成 | 根项目、Huobao、waoowaoo 已写入百炼默认模型；API Key 只做脱敏长度核验。 |
| 4 | 运行项目与关键测试 | 已完成 | OpenAPI 同步、前端类型检查、后端定向测试、服务健康检查已完成；Hugo 因本机缺少命令未运行。 |
| 5 | 触发真实视频生成或本地视频合成 | 已完成 | 已用 `ffmpeg` 从真实素材合成 3 集竖屏 MP4，并写入三套项目数据。 |
| 6 | 补齐架构、功能、接口、Agents 文档 | 已完成 | 已补齐 `docs/`、`site/content/docs/` 与 `backend/` 下的接手、架构、接口、环境和计划文档。 |
| 7 | 最终验证、更新索引并汇报 | 已完成 | 验证结果已记录，并已创建 `feat: add Bailian production workflow` checkpoint commit。 |

## 当前事实

- 当前工作区：`/mnt/d/workplace/FilmCreator`
- 当前日期：2026-05-15
- 当前分支：`main`，本地领先远端 4 个提交。
- 当前未提交既有改动：`docs/GitHubProjects`，视为用户已有进度记录，本任务只在必要时增量更新。
- `ffmpeg` 与 `ffprobe` 已安装并可运行。
- 根 `front/.env` 提供阿里百炼 OpenAI-compatible 地址与 API Key；脚本与数据库配置只记录脱敏长度，不在文档中落明文。
- 根 `backend/jellyfish.db` 已配置：
  - Provider：`p-aliyun-bailian`
  - Text：`m-bailian-text` / `qwen3.6-flash`
  - Image：`m-bailian-image` / `wan2.6-t2i`
  - Video：`m-bailian-video` / `wan2.6-i2v-flash`
- Huobao Drama 已配置 3 条 active AI service config：
  - 文本：OpenAI-compatible 百炼文本入口
  - 图片：百炼图片入口
  - 视频：百炼视频入口
- waoowaoo 已为 `filmcreator_demo` 配置百炼文本、视频、TTS 模型，并把《午夜轨道》项目默认模型指向百炼。
- 百炼文本连通性：
  - `qwen3.5-flash` 调用成功，结果保存到 `docs/demo-assets/midnight-orbit/output/bailian-production-note.md`。
  - `qwen3.6-flash` 返回 `AllocationQuota.FreeTierOnly`，表示该模型在当前账号免费额度模式下不可继续调用。
- 已生成 3 集本地成片：
  - `docs/demo-assets/midnight-orbit/output/videos/midnight-orbit-episode-01.mp4`
  - `docs/demo-assets/midnight-orbit/output/videos/midnight-orbit-episode-02.mp4`
  - `docs/demo-assets/midnight-orbit/output/videos/midnight-orbit-episode-03.mp4`
- 三集视频均为 H.264 MP4，分辨率 `720x1280`，每集约 18 秒。
- Huobao 静态访问已验证：
  - `http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-01.mp4`
  - `http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-02.mp4`
  - `http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-03.mp4`

## 已完成记录

- 读取根 `AGENTS.md`，确认本仓必须先计划、单 Agent 执行、使用 git checkpoint、代码与文档保持可恢复。
- 读取 `external/waoowaoo/standards` 的能力/定价目录入口，确认外部项目存在本地标准资料。
- 识别三套本地项目：
  - 根项目 / Jellyfish 基线：FastAPI + React + OpenAPI generated client。
  - `external/huobao-drama`：Huobao Drama。
  - `external/waoowaoo`：Docker-first 的 waoowaoo Studio。
- 确认 `docs/GitHubProjects` 已记录三项目启动端口、预置《午夜轨道》数据和此前阻塞点。
- 新增根项目阿里百炼 image/video adapter 与 provider registry/capability 注册逻辑：
  - `backend/app/core/integrations/aliyun_bailian/`
  - `backend/app/core/tasks/image_generation_tasks.py`
  - `backend/app/core/tasks/video_generation_tasks.py`
  - `backend/app/services/llm/provider_bootstrap.py`
  - `backend/app/services/llm/provider_registry.py`
- 新增 `backend/scripts/configure_bailian_defaults.py`，可从 `.env` 脱敏读取百炼兼容配置并写入默认模型。
- 后端定向测试通过：`38 passed in 5.05s`。
- 新增 `scripts/produce_midnight_orbit_videos.py`，可重复生成《午夜轨道》3 集本地样片并写入：
  - 根项目 `projects/chapters/shots/files/timeline_clips`
  - Huobao `episodes/storyboards/video_merges`
  - waoowaoo `novel_promotion_episodes/video_editor_projects/novel_promotion_panels`
- `ffprobe` 验证三集输出均为 `720x1280` H.264 MP4。
- `curl --noproxy '*' -I` 验证三集 Huobao 静态 URL 均返回 `HTTP/1.1 200 OK` 与 `content-type: video/mp4`。
- 新增或更新项目文档：
  - `docs/PROJECT_ARCHITECTURE.md`
  - `docs/FEATURES_AND_WORKFLOWS.md`
  - `docs/API_AND_INTEGRATIONS.md`
  - `docs/AGENTS_HANDOFF.md`
  - `site/content/docs/architecture/filmcreator-production-flow.md`
  - `site/content/docs/plans/local-production-progress.md`
  - `site/content/docs/reference/api.md`
  - `site/content/docs/reference/env.md`
  - `backend/AGENTS_OVERVIEW.md`
  - `backend/SCRIPT_PROCESSING_AGENTS.md`
  - `backend/SCRIPT_PROCESSING_API.md`
  - `docs/GitHubProjects`
- OpenAPI 同步完成：
  - 本机 PATH 无直接 `pnpm`，已使用 `npm exec --yes pnpm@9.15.9 -- run openapi:update` 按项目声明版本执行。
- 前端类型检查完成：
  - `npm exec --yes pnpm@9.15.9 -- exec tsc --noEmit`
- 后端定向测试完成：
  - `38 passed in 2.12s`
- 服务运行与健康检查完成：
  - 根后端：`http://127.0.0.1:8000/health` -> 200
  - 根前端：`http://127.0.0.1:7788/` -> 200
  - 外部 Jellyfish 后端：`http://127.0.0.1:18731/health` -> 200
  - 外部 Jellyfish 前端：`http://127.0.0.1:18732/` -> 200
  - Huobao 后端：`http://127.0.0.1:18741/api/v1/health` -> 200
  - waoowaoo 前端：`http://127.0.0.1:18751/zh` -> 200
- 站点验证缺口：
  - 本机缺少 `hugo` 命令，`site` 文档站未能执行 Hugo build。
- Git checkpoint：
  - `feat: add Bailian production workflow`

## 当前阻塞与风险

- 百炼 `qwen3.6-flash` 当前受账号免费额度模式限制；已用 `qwen3.5-flash` 完成真实百炼文本调用验证。
- 真实百炼视频生成仍依赖外部模型权限、额度、公网可拉取参考图 URL 与长时间异步任务；本轮已通过项目内 `ffmpeg` 链路产出可验证成片，并保留百炼视频 adapter 供后续真实供应商任务使用。
- `docs/GitHubProjects` 已有未提交改动，更新时必须避免覆盖既有内容。
- 外部项目各自有独立 git 仓库和依赖栈，修改时需要明确记录修改范围。

## 下一步

1. 汇报改动、验证结果、运行入口和已知缺口。
