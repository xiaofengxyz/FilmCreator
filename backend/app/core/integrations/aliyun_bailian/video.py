"""阿里百炼视频生成：创建与查询异步任务。"""

from __future__ import annotations

from typing import Any

from app.core.contracts.provider import ProviderConfig
from app.core.contracts.video_generation import VideoGenerationInput
from app.core.integrations.aliyun_bailian.video_payload import (
    build_create_video_body,
    video_create_endpoint,
    video_poll_endpoint,
)


class AliyunBailianVideoApiAdapter:
    """百炼视频任务 HTTP 适配器，封装提交和轮询请求。"""

    async def create_video(
        self,
        *,
        cfg: ProviderConfig,
        input_: VideoGenerationInput,
        timeout_s: float,
    ) -> str:
        """提交百炼视频任务并返回供应商 task_id。"""
        try:
            import httpx
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("httpx is required for video generation tasks") from e

        body, first_last_frame = build_create_video_body(input_)
        headers = {
            "Authorization": f"Bearer {cfg.api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        }
        url = video_create_endpoint(base_url=cfg.base_url, first_last_frame=first_last_frame)

        async with httpx.AsyncClient(timeout=timeout_s) as client:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            task_id = str((data.get("output") or {}).get("task_id") or data.get("task_id") or "")
            if not task_id:
                raise RuntimeError(f"Bailian video create missing task_id: {data!r}")
            return task_id

    async def get_video_task(
        self,
        *,
        cfg: ProviderConfig,
        task_id: str,
        timeout_s: float,
    ) -> dict[str, Any]:
        """查询百炼异步视频任务状态。"""
        try:
            import httpx
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("httpx is required for video generation tasks") from e

        headers = {
            "Authorization": f"Bearer {cfg.api_key}",
            "Content-Type": "application/json",
        }
        url = video_poll_endpoint(base_url=cfg.base_url, task_id=task_id)

        async with httpx.AsyncClient(timeout=timeout_s) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
