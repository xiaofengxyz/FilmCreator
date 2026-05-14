# Script Processing Agents

更新时间：2026-05-15

## 职责

Script Processing Agents 负责把小说 / 剧本转成后续制片可用的结构化信息。它们只输出业务数据，不直接承担视频运行时状态管理。

## 典型能力

- 剧本结构分析。
- 章节拆分。
- 分镜 / 镜头表提取。
- 角色、场景、道具、服装候选提取。
- 对白候选提取。
- 面向图片 / 视频生成的提示词草稿。

## 与 Studio 的关系

Script Processing 产出候选数据后，应进入 Studio 的人工确认流程：

```text
script-processing output
  -> studio candidates
  -> edit / confirm / ignore
  -> shot.status ready
  -> generation workspace
```

`shot.status` 不用于表达图片或视频任务是否运行中；运行时状态统一来自任务系统。

## Provider 选择

当前默认 LLM Provider 已可指向阿里百炼。若 `qwen3.6-flash` 受账号额度限制，可回退到已验证可用的 `qwen3.5-flash`。

## 实现约束

- API 层不写复杂业务逻辑。
- Agent 的输入 / 输出契约应尽量放在 schema 或 contract 层，避免散落在 route 中。
- 新增公共 DTO 时优先放入 `app/core/contracts`，不要让 `integrations` 依赖 `tasks` 类型模块。
- 输出字段含义变更时，同步更新 OpenAPI、前端 generated types 和文档。
