# FilmCreator 接口与集成说明

更新时间：2026-05-15

## 根项目 API

根后端是 FastAPI，默认前缀为 `/api/v1`，响应壳统一为：

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "meta": null
}
```

主要接口分组：

| 分组 | 前缀 | 说明 |
| --- | --- | --- |
| 健康检查 | `/health`, `/api/v1/health` | 服务存活检查 |
| 模型管理 | `/api/v1/llm/*` | Provider、Model、默认模型设置、视频选项 |
| Studio | `/api/v1/studio/*` | 项目、章节、镜头、实体、文件、提示词、时间线 |
| Film | `/api/v1/film/*` | 图片任务、视频任务、任务状态 |
| Script Processing | `/api/v1/script-processing/*` | 剧本处理 Agent 能力入口 |
| OpenAPI | `/openapi.json`, `/docs`, `/redoc` | 机器可读接口与 Swagger 文档 |

前端必须使用 `front/src/services/generated` 的 OpenAPI generated client 调用后端；API 变更后运行：

```bash
cd front
pnpm run openapi:update
```

## 阿里百炼集成

`.env` 中的百炼 OpenAI-compatible 地址和 API Key 由本地脚本读取，不在文档中记录明文。

根项目 Provider 配置：

| 类别 | 默认模型 | 说明 |
| --- | --- | --- |
| text | `qwen3.6-flash` / 可用回退 `qwen3.5-flash` | OpenAI-compatible Chat Completions |
| image | `wan2.6-t2i` | DashScope async image task |
| video | `wan2.6-i2v-flash` | DashScope async video task |

注意：

- 当前 `qwen3.5-flash` 已完成真实文本调用验证。
- 当前 `qwen3.6-flash` 返回 `AllocationQuota.FreeTierOnly`，需要账号侧关闭“仅免费额度”或切换可用模型。
- 视频生成通常要求外部供应商能拉取参考图 URL；本地文件路径不能直接作为云端生成输入。

## Huobao Drama 接口

本地已验证后端端口：`18741`。

主要路径：

| 路径 | 说明 |
| --- | --- |
| `/api/v1/health` | 健康检查 |
| `/api/v1/ai-configs` | AI 服务配置 |
| `/api/v1/dramas` | 剧集项目 |
| `/api/v1/episodes` | 分集 |
| `/api/v1/storyboards` | 分镜 |
| `/api/v1/compose/storyboards/:id/compose` | 单镜头 ffmpeg 合成 |
| `/api/v1/compose/episodes/:id/compose-all` | 批量合成 |
| `/api/v1/merge/episodes/:id/merge` | 分集合并 |
| `/static/*` | 本地静态素材与视频产物 |

本次成片静态路径：

```text
http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-01.mp4
http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-02.mp4
http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-03.mp4
```

## waoowaoo 接口

本地已验证端口：

- App：`18751`
- Bull Board：`18752`
- MySQL：`18753`
- Redis：`18754`
- MinIO：`18755` / `18756`

本次为了让 UI 直接可播放，`novel_promotion_panels.videoUrl` 与 `video_editor_projects.outputUrl` 使用 Huobao 静态 HTTP URL，不写入 MinIO 对象。

## 产物验证命令

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,codec_name \
  -show_entries format=duration \
  -of json docs/demo-assets/midnight-orbit/output/videos/midnight-orbit-episode-01.mp4

curl --noproxy '*' -I \
  http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-01.mp4
```
