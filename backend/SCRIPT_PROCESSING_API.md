# Script Processing API

更新时间：2026-05-15

## API 前缀

根后端在 `app/api/v1/routes/script_processing.py` 中注册：

```text
/api/v1/script-processing/*
```

所有接口使用统一响应壳：

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "meta": null
}
```

## 接口职责

Script Processing API 用于触发剧本处理能力，包括但不限于：

- 文本清洗与结构化。
- 章节拆分。
- 分镜提取。
- 资产候选提取。
- 对白候选提取。
- 提示词辅助生成。

这些接口不直接表示运行时任务状态；如果触发异步任务，应通过任务系统查询状态。

## 调用约束

- 前端调用必须通过 OpenAPI generated client。
- API 入参 / 出参发生变化后，运行 `pnpm run openapi:update`。
- route 只负责收参、鉴权、调用 service、组织响应。
- service 负责业务逻辑、状态流转和数据编排。

## 相关文档

- `../docs/API_AND_INTEGRATIONS.md`
- `../docs/PROJECT_ARCHITECTURE.md`
- `../docs/TASK_PROGRESS_INDEX.md`
- `../site/content/docs/reference/api.md`
