"""阿里百炼视频能力声明与覆盖注册。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.core.integrations.video_capabilities import ALLOWED_RATIOS, VideoModelCapability

if TYPE_CHECKING:
    from app.core.contracts.video_generation import VideoGenerationInput


_BAILIAN_DEFAULT = VideoModelCapability(
    supports_seed=True,
    supports_watermark=True,
    allowed_ratios=set(ALLOWED_RATIOS),
    default_ratio="9:16",
    min_seconds=1,
)

_BAILIAN_MODEL_OVERRIDES: dict[str, VideoModelCapability] = {}


def register_aliyun_bailian_video_capability(
    *,
    model_prefix: str,
    capability: VideoModelCapability,
) -> None:
    """注册百炼视频模型能力覆盖，按最长前缀匹配。"""
    prefix = model_prefix.strip().lower()
    if not prefix:
        raise ValueError("model_prefix must not be empty")
    _BAILIAN_MODEL_OVERRIDES[prefix] = capability


def clear_aliyun_bailian_video_capability_overrides() -> None:
    """清空百炼视频模型能力覆盖，主要用于测试隔离。"""
    _BAILIAN_MODEL_OVERRIDES.clear()


def _pick_override(model: str | None) -> VideoModelCapability | None:
    """按最长前缀选择最具体的能力覆盖。"""
    if not model:
        return None
    value = model.strip().lower()
    if not value:
        return None
    for prefix, cap in sorted(_BAILIAN_MODEL_OVERRIDES.items(), key=lambda item: len(item[0]), reverse=True):
        if value.startswith(prefix):
            return cap
    return None


def resolve_aliyun_bailian_video_capability(model: str | None) -> VideoModelCapability:
    """解析百炼视频模型能力，未命中覆盖时返回保守默认能力。"""
    return _pick_override(model) or _BAILIAN_DEFAULT


def validate_aliyun_bailian_video_options(input_: VideoGenerationInput) -> None:
    """百炼视频能力校验入口，保持与其他供应商一致的校验路径。"""
    from app.core.contracts.video_generation import VideoGenerationInput
    from app.core.integrations.video_capabilities import validate_video_options

    assert isinstance(input_, VideoGenerationInput)
    validate_video_options(provider="aliyun_bailian", model=input_.model, input_=input_)
