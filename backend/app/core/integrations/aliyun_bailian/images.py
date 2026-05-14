"""阿里百炼图片生成适配器。"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from app.core.contracts.image_generation import ImageGenerationInput, ImageGenerationResult, ImageItem
from app.core.contracts.provider import ProviderConfig
from app.core.integrations.aliyun_bailian.image_capabilities import validate_aliyun_bailian_image_options
from app.core.integrations.aliyun_bailian.video_payload import normalize_dashscope_base_url, video_poll_endpoint
from app.core.integrations.image_capabilities import resolve_image_size


class AliyunBailianImageApiAdapter:
    """百炼图片生成 HTTP 适配器，内部处理异步任务轮询。"""

    async def generate(
        self,
        *,
        cfg: ProviderConfig,
        inp: ImageGenerationInput,
        timeout_s: float,
    ) -> ImageGenerationResult:
        """提交百炼图片任务，必要时轮询到成功结果。"""
        try:
            import httpx
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("httpx is required for image generation tasks") from e

        resolved_size = resolve_image_size(
            provider="aliyun_bailian",
            model=inp.model,
            purpose=inp.purpose,
            target_ratio=inp.target_ratio,
            resolution_profile=inp.resolution_profile,
            requested_size=inp.size,
        )
        resolved_input = inp.model_copy(update={"size": _normalize_size(resolved_size)})
        validate_aliyun_bailian_image_options(resolved_input)

        headers = {
            "Authorization": f"Bearer {cfg.api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        }
        body = _build_image_body(resolved_input)
        base_url = normalize_dashscope_base_url(cfg.base_url)
        submit_url = f"{base_url}/api/v1/services/aigc/image-generation/generation"

        async with httpx.AsyncClient(timeout=timeout_s) as client:
            response = await client.post(submit_url, headers=headers, json=body)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            task_id = str((data.get("output") or {}).get("task_id") or data.get("task_id") or "")
            if not task_id:
                return _parse_image_payload(data, provider_task_id=None)

            deadline = time.monotonic() + timeout_s
            while True:
                task_response = await client.get(
                    video_poll_endpoint(base_url=cfg.base_url, task_id=task_id),
                    headers={k: v for k, v in headers.items() if k != "X-DashScope-Async"},
                )
                task_response.raise_for_status()
                task_data: dict[str, Any] = task_response.json()
                status = str((task_data.get("output") or {}).get("task_status") or "").upper()
                if status == "SUCCEEDED":
                    return _parse_image_payload(task_data, provider_task_id=task_id)
                if status == "FAILED":
                    raise RuntimeError(f"Bailian image task failed: {task_data!r}")
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Bailian image task timed out: task_id={task_id}")
                await asyncio.sleep(2.0)


def _normalize_size(size: str | None) -> str | None:
    """百炼图片 API 使用 `*` 分隔尺寸，兼容业务侧 `x` 写法。"""
    return size.replace("x", "*") if size else None


def _build_image_body(inp: ImageGenerationInput) -> dict[str, Any]:
    """构建百炼图片生成请求体。"""
    parameters: dict[str, Any] = {
        "n": inp.n,
        "prompt_extend": True,
        "watermark": bool(inp.watermark) if inp.watermark is not None else False,
    }
    if inp.size:
        parameters["size"] = inp.size
    if inp.seed is not None:
        parameters["seed"] = int(inp.seed)

    return {
        "model": inp.model or "wan2.6-t2i",
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": inp.prompt}],
                }
            ],
        },
        "parameters": parameters,
    }


def _extract_image_urls(data: dict[str, Any]) -> list[str]:
    """从百炼同步或异步响应中提取图片 URL。"""
    output = data.get("output") if isinstance(data.get("output"), dict) else {}
    choices = output.get("choices") if isinstance(output, dict) else None
    urls: list[str] = []
    if isinstance(choices, list):
        for choice in choices:
            message = choice.get("message") if isinstance(choice, dict) else {}
            content = message.get("content") if isinstance(message, dict) else []
            if not isinstance(content, list):
                continue
            for item in content:
                if isinstance(item, dict) and isinstance(item.get("image"), str):
                    urls.append(item["image"])
    results = output.get("results") if isinstance(output, dict) else None
    if isinstance(results, list):
        for item in results:
            if isinstance(item, dict) and isinstance(item.get("url"), str):
                urls.append(item["url"])
    return urls


def _parse_image_payload(data: dict[str, Any], *, provider_task_id: str | None) -> ImageGenerationResult:
    """解析百炼图片响应为统一结果。"""
    images = [ImageItem(url=url) for url in _extract_image_urls(data)]
    if not images:
        raise RuntimeError(f"Bailian image response has no usable image url: {data!r}")
    status = str((data.get("output") or {}).get("task_status") or data.get("status") or "succeeded")
    return ImageGenerationResult(
        images=images,
        provider="aliyun_bailian",
        provider_task_id=provider_task_id,
        status=status.lower(),
    )
