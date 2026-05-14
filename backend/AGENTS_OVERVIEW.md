# Backend Agents Overview

更新时间：2026-05-15

## 目标

后端 Agent 能力用于把剧本、资产、镜头、图片和视频任务串成可恢复的制片流程。本文是后端目录内的快速接手入口，详细项目级状态见 `../docs/TASK_PROGRESS_INDEX.md`。

## 分层职责

- `app/api/v1/routes/`：API 层，只负责收参、依赖注入、调用 service 和组织响应。
- `app/services/`：业务逻辑层，负责状态流转、跨实体校验、文件 / 存储交互和任务编排。
- `app/core/contracts/`：跨层 DTO、ProviderConfig、图片 / 视频生成输入输出契约。
- `app/core/integrations/`：供应商协议适配，当前包含 OpenAI、火山、阿里百炼等能力。
- `app/core/tasks/`：任务封装和执行分派，不定义跨层 DTO。
- `app/models/`：SQLAlchemy ORM 模型。

## 当前百炼能力

当前根后端已注册 `aliyun_bailian`：

- text：OpenAI-compatible Chat Completions。
- image：DashScope async image task。
- video：DashScope async video task。

默认模型可通过以下命令写入本地 SQLite：

```bash
uv run python scripts/configure_bailian_defaults.py --env .env --env ../front/.env --db jellyfish.db
```

脚本只输出 API Key 长度，不输出明文。

## 任务状态

运行时生成状态来自任务系统，不写入 `shot.status`。`shot.status` 只表达信息提取确认状态：

- `pending`：仍有提取确认工作。
- `ready`：提取确认已完成。

视频生成准备度由独立 readiness / runtime summary 表达。

## 验证命令

```bash
uv run pytest --capture=no tests/test_llm_manage.py tests/test_llm_api_responses.py tests/test_task_registry.py tests/core/integrations/test_video_adapters.py tests/core/integrations/test_video_capabilities.py tests/core/integrations/test_image_adapters.py tests/core/integrations/test_image_capabilities.py -q
```

如果修改 API schema，必须到 `front/` 运行：

```bash
pnpm run openapi:update
```
