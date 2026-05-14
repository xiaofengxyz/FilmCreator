# FilmCreator Agents 接手文档

更新时间：2026-05-15

## 接手时先读

1. `AGENTS.md`：全局工程规则和项目规则。
2. `docs/TASK_PROGRESS_INDEX.md`：当前任务进度、阻塞与恢复入口。
3. `docs/PROJECT_ARCHITECTURE.md`：项目定位、目录、分层与百炼接入状态。
4. `docs/API_AND_INTEGRATIONS.md`：接口、端口、百炼和外部项目集成。
5. `docs/demo-assets/midnight-orbit/output/videos/manifest.md`：本次三集成片清单。

## 当前执行原则

- 必须先计划再执行。
- 本仓默认单 Agent 执行，不启动多 Agent。
- 不运行破坏性 git 命令，不覆盖用户已有改动。
- 修改 API、状态模型或 generated type 后，运行 `pnpm run openapi:update`。
- 前端改动后至少运行 `pnpm exec tsc --noEmit`。
- 后端改动后至少运行相关 pytest 或语法 / 导入校验。
- 每个复杂阶段后更新 `docs/TASK_PROGRESS_INDEX.md`。

## 当前已完成

- 根项目新增阿里百炼 provider / image / video adapter。
- 根项目 SQLite 已写入百炼默认模型设置。
- Huobao AI service config 已写入百炼文本、图片、视频配置。
- waoowaoo `filmcreator_demo` 已配置百炼文本、视频和 TTS 模型。
- `qwen3.5-flash` 百炼文本调用成功；`qwen3.6-flash` 当前受免费额度模式限制。
- `scripts/produce_midnight_orbit_videos.py` 已生成 3 集《午夜轨道》MP4。
- 3 集产物已挂载到根项目、Huobao 和 waoowaoo 数据库。

## 常用命令

```bash
# 查看工作区
git status --short

# 重新配置百炼默认模型
cd backend
uv run python scripts/configure_bailian_defaults.py --env .env --env ../front/.env --db jellyfish.db

# 重新生成 3 集本地视频并写入三套项目
cd ..
python3 scripts/produce_midnight_orbit_videos.py

# 后端定向测试
cd backend
uv run pytest --capture=no tests/test_llm_manage.py tests/test_llm_api_responses.py tests/test_task_registry.py tests/core/integrations/test_video_adapters.py tests/core/integrations/test_video_capabilities.py tests/core/integrations/test_image_adapters.py tests/core/integrations/test_image_capabilities.py -q

# 前端类型检查
cd ../front
pnpm exec tsc --noEmit
```

## 不要做

- 不要把 API Key、数据库密码或 token 写入文档或提交说明。
- 不要把 `shot.status` 当作运行时生成状态。
- 不要让任务中心承载业务重详情。
- 不要把前端调用改回手写 service 封装。
- 不要修改已固化 release note，除非用户明确指定。

## 恢复提示

如果上下文压缩或会话中断，继续执行前先确认：

- `docs/TASK_PROGRESS_INDEX.md` 的“下一步”。
- `git status --short` 是否出现用户已有改动。
- 三套服务健康状态是否仍可访问。
- `docs/demo-assets/midnight-orbit/output/videos/` 是否仍有 3 集 MP4。
