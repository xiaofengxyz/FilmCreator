---
title: "FilmCreator 制片流程"
weight: 42
description: "当前真实生效的短剧制片链路、百炼接入与本地成片产物挂载方式。"
---

> 本文属于“当前架构”文档，只记录已经落地的实现和本地验证事实。

## 工作区构成

当前 FilmCreator 工作区包含四部分：

- 根项目 Jellyfish：FastAPI 后端、React 前端、OpenAPI generated client。
- `external/huobao-drama`：Huobao Drama 的 TypeScript 剧集 / 分镜 / 合成实现。
- `external/waoowaoo`：Docker-first 的 waoowaoo Studio。
- `site`：Hugo 文档站。

## 主流程

```text
小说 / 剧本
  -> 章节
  -> 分镜
  -> 资产 / 对白 / 场景确认
  -> 关键帧与参考图
  -> 图片 / 视频生成任务
  -> ffmpeg 合成或拼接
  -> 成片输出
```

职责边界：

- 分镜编辑页负责“准备”。
- 分镜工作室负责“生成”。
- 任务中心只展示通用任务状态。

## 百炼供应商

根项目已注册 `aliyun_bailian`，支持 text / image / video 三类模型。

| 类别 | 默认模型 | 说明 |
| --- | --- | --- |
| text | `qwen3.6-flash`，可用回退 `qwen3.5-flash` | OpenAI-compatible Chat Completions |
| image | `wan2.6-t2i` | DashScope 图片任务 |
| video | `wan2.6-i2v-flash` | DashScope 视频任务 |

当前验证事实：

- `qwen3.5-flash` 已完成真实文本调用。
- `qwen3.6-flash` 在当前账号下返回 `AllocationQuota.FreeTierOnly`。
- 视频供应商任务仍依赖可被云端拉取的参考图 URL、模型权限和额度。

## 本地成片挂载

`scripts/produce_midnight_orbit_videos.py` 会生成 3 集《午夜轨道》竖屏 MP4，并同步写入三套项目数据：

- 根项目：`projects / chapters / shots / files / timeline_clips`
- Huobao：`episodes / storyboards / video_merges`
- waoowaoo：`novel_promotion_episodes / video_editor_projects / novel_promotion_panels`

产物位置：

- `docs/demo-assets/midnight-orbit/output/videos/`
- `backend/generated_outputs/midnight-orbit/`
- `external/huobao-drama/data/static/filmcreator/midnight-orbit/`

Huobao 静态 URL：

```text
http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-01.mp4
http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-02.mp4
http://127.0.0.1:18741/static/filmcreator/midnight-orbit/episode-03.mp4
```
