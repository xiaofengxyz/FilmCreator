# FilmCreator 项目架构

更新时间：2026-05-15

## 项目定位

FilmCreator 是一个面向短剧 / 漫剧 / AI 影视生产的本地工作区。当前工作区同时维护三类实现：

- 根项目 Jellyfish：FastAPI + React + OpenAPI generated client，是本仓主要可修改代码。
- `external/huobao-drama`：Huobao Drama，用于剧集、分镜、素材、视频合成的 TypeScript 实现。
- `external/waoowaoo`：waoowaoo Studio，用 Docker 运行 Next.js、MySQL、Redis、MinIO 与任务队列。
- `site`：Hugo 文档站，用于沉淀架构、指南、计划和参考资料。

## 核心生产链路

```text
小说 / 剧本
  -> 章节拆分
  -> 分镜提取
  -> 资产 / 对白 / 场景确认
  -> 首帧 / 尾帧 / 关键帧准备
  -> 图片 / 视频生成
  -> ffmpeg 合成与拼接
  -> 成片输出
```

当前职责边界：

- 分镜编辑页负责“准备”：提取、确认、修正资产和对白，并将镜头推进到 `ready`。
- 分镜工作室负责“生成”：视频准备度、关键帧、图片、视频参数与视频生成。
- 任务中心只展示通用任务状态，不承载业务详情和调试上下文。

## 根项目分层

```text
backend/
  app/api/v1/routes/      # FastAPI 路由层：收参、鉴权、响应组织
  app/services/           # 业务逻辑、状态流转、数据编排
  app/core/contracts/     # 跨层 DTO 与供应商配置契约
  app/core/integrations/  # 供应商协议适配
  app/core/tasks/         # 任务封装、分派与执行编排
  app/models/             # SQLAlchemy ORM 模型
front/
  src/services/generated/ # OpenAPI generated client
  src/pages/              # 工作台页面
site/
  content/docs/architecture/ # 当前真实架构
  content/docs/plans/        # 正在推进的计划
  content/docs/reference/    # 稳定参考资料
```

## 阿里百炼接入状态

根项目新增了 `aliyun_bailian` 供应商能力：

- 文本模型：`qwen3.5-flash` 已完成真实调用验证；`qwen3.6-flash` 当前受账号免费额度模式限制。
- 图片模型：默认配置为 `wan2.6-t2i`。
- 视频模型：默认配置为 `wan2.6-i2v-flash`。
- Provider / Model / Settings 默认值可通过 `backend/scripts/configure_bailian_defaults.py` 写入 SQLite。

供应商代码位置：

- `backend/app/core/integrations/aliyun_bailian/`
- `backend/app/core/tasks/image_generation_tasks.py`
- `backend/app/core/tasks/video_generation_tasks.py`
- `backend/app/services/llm/provider_bootstrap.py`
- `backend/app/services/llm/provider_registry.py`

## 本地成片产物

`scripts/produce_midnight_orbit_videos.py` 会用 `docs/demo-assets/midnight-orbit` 中的真实素材生成 3 集竖屏 MP4，并写入三套项目数据。

输出位置：

- 仓库产物：`docs/demo-assets/midnight-orbit/output/videos/`
- 根项目挂载：`backend/generated_outputs/midnight-orbit/`
- Huobao 静态文件：`external/huobao-drama/data/static/filmcreator/midnight-orbit/`
- 产物清单：`docs/demo-assets/midnight-orbit/output/videos/manifest.md`

已验证三集视频均为 H.264 MP4、`720x1280`、每集约 18 秒，并可通过 Huobao 后端静态路径访问。

## 恢复入口

长任务或上下文压缩后，优先读取：

1. `docs/TASK_PROGRESS_INDEX.md`
2. `docs/AGENTS_HANDOFF.md`
3. `docs/demo-assets/midnight-orbit/output/videos/manifest.md`
4. `site/content/docs/plans/local-production-progress.md`
