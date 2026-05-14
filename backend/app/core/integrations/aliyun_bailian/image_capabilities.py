"""阿里百炼图片能力声明与覆盖注册。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.core.integrations.image_capabilities import ImageModelCapability

if TYPE_CHECKING:
    from app.core.contracts.image_generation import ImageGenerationInput


_BAILIAN_RATIO_SIZE_PROFILES = {
    "16:9": {"standard": "1696*960", "high": "1696*960"},
    "9:16": {"standard": "960*1696", "high": "960*1696"},
    "1:1": {"standard": "1280*1280", "high": "1280*1280"},
}

_BAILIAN_DEFAULT = ImageModelCapability(
    supports_seed=True,
    supports_watermark=True,
    allowed_sizes={size for profiles in _BAILIAN_RATIO_SIZE_PROFILES.values() for size in profiles.values()},
    supported_ratios=set(_BAILIAN_RATIO_SIZE_PROFILES.keys()),
    default_resolution_profile="standard",
    ratio_size_profiles=_BAILIAN_RATIO_SIZE_PROFILES,
    min_n=1,
    max_n=1,
)

_BAILIAN_MODEL_OVERRIDES: dict[str, ImageModelCapability] = {}


def register_aliyun_bailian_image_capability(
    *,
    model_prefix: str,
    capability: ImageModelCapability,
) -> None:
    """注册百炼图片模型能力覆盖，按最长前缀匹配。"""
    prefix = model_prefix.strip().lower()
    if not prefix:
        raise ValueError("model_prefix must not be empty")
    _BAILIAN_MODEL_OVERRIDES[prefix] = capability


def clear_aliyun_bailian_image_capability_overrides() -> None:
    """清空百炼图片模型能力覆盖，主要用于测试隔离。"""
    _BAILIAN_MODEL_OVERRIDES.clear()


def _pick_override(model: str | None) -> ImageModelCapability | None:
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


def resolve_aliyun_bailian_image_capability(model: str | None) -> ImageModelCapability:
    """解析百炼图片模型能力，未命中覆盖时返回官方异步图像接口默认能力。"""
    return _pick_override(model) or _BAILIAN_DEFAULT


def validate_aliyun_bailian_image_options(input_: ImageGenerationInput) -> None:
    """百炼图片能力校验入口，保持与其他供应商一致的校验路径。"""
    from app.core.contracts.image_generation import ImageGenerationInput
    from app.core.integrations.image_capabilities import validate_image_options

    assert isinstance(input_, ImageGenerationInput)
    validate_image_options(provider="aliyun_bailian", model=input_.model, input_=input_)
