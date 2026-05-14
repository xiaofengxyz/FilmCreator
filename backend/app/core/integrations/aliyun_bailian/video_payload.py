"""阿里百炼视频生成请求体构建。"""

from __future__ import annotations

from typing import Any

from app.core.contracts.video_generation import VideoGenerationInput, _strip_optional_b64
from app.core.integrations.aliyun_bailian.video_capabilities import validate_aliyun_bailian_video_options
from app.core.integrations.openai.video_payload import to_image_data_url

FIRST_LAST_FRAME_ONLY_MODELS = {"wan2.2-kf2v-flash", "wanx2.1-kf2v-plus"}
FIRST_LAST_FRAME_CAPABLE_MODELS = {*FIRST_LAST_FRAME_ONLY_MODELS, "wan2.7-i2v"}


def normalize_dashscope_base_url(base_url: str | None) -> str:
    """把 OpenAI-compatible 地址归一到 DashScope 官方 API 根地址。"""
    raw = (base_url or "https://dashscope.aliyuncs.com").strip().rstrip("/")
    for suffix in ("/compatible-mode/v1", "/api/v1"):
        if raw.endswith(suffix):
            raw = raw[: -len(suffix)]
    return raw or "https://dashscope.aliyuncs.com"


def video_create_endpoint(*, base_url: str | None, first_last_frame: bool) -> str:
    """根据生成模式返回百炼视频提交端点。"""
    root = normalize_dashscope_base_url(base_url)
    path = (
        "/api/v1/services/aigc/image2video/video-synthesis"
        if first_last_frame
        else "/api/v1/services/aigc/video-generation/video-synthesis"
    )
    return f"{root}{path}"


def video_poll_endpoint(*, base_url: str | None, task_id: str) -> str:
    """返回百炼异步任务查询端点。"""
    root = normalize_dashscope_base_url(base_url)
    return f"{root}/api/v1/tasks/{task_id}"


def _model_name(input_: VideoGenerationInput) -> str:
    """解析视频模型名，未传时使用百炼轻量图生视频模型。"""
    return (input_.model or "wan2.6-i2v-flash").strip()


def _reference_value(raw: str | None) -> str | None:
    """归一化参考图值；保留 URL/data URL，裸 base64 补为 data URL。"""
    value = _strip_optional_b64(raw)
    if not value:
        return None
    if value.startswith(("http://", "https://", "oss://", "data:image/")):
        return value
    return to_image_data_url(value)


def _pick_single_reference(input_: VideoGenerationInput) -> str | None:
    """百炼普通图生视频使用单参考图，优先首帧，其次关键帧、尾帧。"""
    return (
        _reference_value(input_.first_frame_base64)
        or _reference_value(input_.key_frame_base64)
        or _reference_value(input_.last_frame_base64)
    )


def _resolution_for_ratio(ratio: str | None) -> str:
    """将业务比例映射为百炼分辨率档位。"""
    if ratio == "16:9":
        return "1080P"
    return "720P"


def build_create_video_body(input_: VideoGenerationInput) -> tuple[dict[str, Any], bool]:
    """构建百炼视频提交体，并返回是否为首尾帧模式。"""
    validate_aliyun_bailian_video_options(input_)
    model = _model_name(input_)
    first_frame = _reference_value(input_.first_frame_base64)
    last_frame = _reference_value(input_.last_frame_base64)
    first_last_frame = bool(first_frame and last_frame)

    if model in FIRST_LAST_FRAME_ONLY_MODELS and not first_last_frame:
        raise RuntimeError(f"Bailian model requires first and last frame references: {model}")
    if first_last_frame and model not in FIRST_LAST_FRAME_CAPABLE_MODELS:
        raise RuntimeError(f"Bailian model does not support last frame reference: {model}")

    body: dict[str, Any] = {"model": model}
    prompt = (input_.prompt or "").strip()
    if first_last_frame:
        body["input"] = {
            "first_frame_url": first_frame,
            "last_frame_url": last_frame,
        }
    else:
        image_ref = _pick_single_reference(input_)
        if not image_ref:
            raise RuntimeError("Bailian video generation requires at least one reference frame")
        body["input"] = {"img_url": image_ref}

    if prompt:
        body["input"]["prompt"] = prompt

    parameters: dict[str, Any] = {
        "resolution": _resolution_for_ratio(input_.ratio),
        "watermark": bool(input_.watermark) if input_.watermark is not None else False,
    }
    if input_.seconds is not None:
        parameters["duration"] = int(input_.seconds)
    if input_.seed is not None and input_.seed >= 0:
        parameters["seed"] = int(input_.seed)
    body["parameters"] = parameters
    return body, first_last_frame
