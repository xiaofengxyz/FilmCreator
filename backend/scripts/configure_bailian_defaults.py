#!/usr/bin/env python3
"""将本地 SQLite 数据库的默认模型配置为阿里百炼。

该脚本只打印配置摘要，不输出 API Key 明文。默认从 `backend/.env`
和仓库根 `front/.env` 读取变量，兼容用户把 DashScope Key 放在前端
演示环境文件中的情况。
"""

from __future__ import annotations

import argparse
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


PROVIDER_ID = "p-aliyun-bailian"
TEXT_MODEL_ID = "m-bailian-text"
IMAGE_MODEL_ID = "m-bailian-image"
VIDEO_MODEL_ID = "m-bailian-video"


@dataclass(frozen=True, slots=True)
class BailianDefaults:
    """脚本写入数据库所需的百炼默认配置。"""

    api_key: str
    text_base_url: str
    media_base_url: str
    text_model: str
    image_model: str
    video_model: str


def parse_env_file(path: Path) -> dict[str, str]:
    """解析简单 `.env` 文件，返回非注释的 KEY=VALUE 字典。"""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        normalized = value.strip().strip('"').strip("'")
        values[key.strip()] = normalized
    return values


def load_env(paths: list[Path]) -> dict[str, str]:
    """按路径顺序加载环境变量，后读取的文件只补充缺失键。"""
    merged: dict[str, str] = {}
    for path in paths:
        for key, value in parse_env_file(path).items():
            if value and key not in merged:
                merged[key] = value
    return merged


def pick_first(values: dict[str, str], keys: list[str], default: str = "") -> str:
    """按候选键顺序读取第一个非空值。"""
    for key in keys:
        value = values.get(key, "").strip()
        if value:
            return value
    return default


def infer_media_base_url(text_base_url: str) -> str:
    """从 OpenAI-compatible URL 推断 DashScope 官方媒体 API 根地址。"""
    parsed = urlparse(text_base_url)
    if not parsed.scheme or not parsed.netloc:
        return "https://dashscope.aliyuncs.com"
    return f"{parsed.scheme}://{parsed.netloc}"


def build_defaults(env_values: dict[str, str]) -> BailianDefaults:
    """从环境变量构造百炼默认配置，并在缺少 Key 时抛出清晰错误。"""
    api_key = pick_first(
        env_values,
        [
            "BAILIAN_API_KEY",
            "ALIYUN_BAILIAN_API_KEY",
            "DASHSCOPE_API_KEY",
            "QWEN_API_KEY",
            "VITE_API_KEY",
        ],
    )
    if not api_key:
        raise RuntimeError("未找到百炼 API Key：请设置 BAILIAN_API_KEY / DASHSCOPE_API_KEY / VITE_API_KEY")

    text_base_url = pick_first(
        env_values,
        [
            "BAILIAN_BASE_URL",
            "ALIYUN_BAILIAN_BASE_URL",
            "DASHSCOPE_BASE_URL",
            "VITE_API_URL",
        ],
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    media_base_url = pick_first(
        env_values,
        [
            "BAILIAN_MEDIA_BASE_URL",
            "DASHSCOPE_MEDIA_BASE_URL",
        ],
        infer_media_base_url(text_base_url),
    )

    return BailianDefaults(
        api_key=api_key,
        text_base_url=text_base_url.rstrip("/"),
        media_base_url=media_base_url.rstrip("/"),
        text_model=pick_first(env_values, ["BAILIAN_TEXT_MODEL", "DASHSCOPE_TEXT_MODEL"], "qwen3.6-flash"),
        image_model=pick_first(env_values, ["BAILIAN_IMAGE_MODEL", "DASHSCOPE_IMAGE_MODEL"], "wan2.6-t2i"),
        video_model=pick_first(env_values, ["BAILIAN_VIDEO_MODEL", "DASHSCOPE_VIDEO_MODEL"], "wan2.6-i2v-flash"),
    )


def upsert_provider(conn: sqlite3.Connection, defaults: BailianDefaults) -> None:
    """写入或更新阿里百炼 Provider，按类别设置文本与媒体 Base URL。"""
    conn.execute(
        """
        INSERT INTO providers (
            id, name, base_url, image_base_url, video_base_url,
            api_key, api_secret, description, status, created_by
        )
        VALUES (?, ?, ?, ?, ?, ?, '', ?, 'active', 'codex')
        ON CONFLICT(id) DO UPDATE SET
            name=excluded.name,
            base_url=excluded.base_url,
            image_base_url=excluded.image_base_url,
            video_base_url=excluded.video_base_url,
            api_key=excluded.api_key,
            description=excluded.description,
            status='active',
            updated_at=CURRENT_TIMESTAMP
        """,
        (
            PROVIDER_ID,
            "阿里百炼",
            defaults.text_base_url,
            defaults.media_base_url,
            defaults.media_base_url,
            defaults.api_key,
            "由 configure_bailian_defaults.py 写入，用于文本、图片、视频默认模型。",
        ),
    )


def upsert_model(conn: sqlite3.Connection, *, model_id: str, name: str, category: str) -> None:
    """写入或更新单个模型记录。"""
    conn.execute(
        """
        INSERT INTO models (id, name, category, provider_id, params, description, created_by)
        VALUES (?, ?, ?, ?, '{}', ?, 'codex')
        ON CONFLICT(id) DO UPDATE SET
            name=excluded.name,
            category=excluded.category,
            provider_id=excluded.provider_id,
            description=excluded.description,
            updated_at=CURRENT_TIMESTAMP
        """,
        (
            model_id,
            name,
            category,
            PROVIDER_ID,
            f"阿里百炼默认 {category} 模型。",
        ),
    )


def upsert_model_settings(conn: sqlite3.Connection) -> None:
    """将全局默认模型指向百炼文本、图片与视频模型。"""
    conn.execute(
        """
        INSERT INTO model_settings (
            id, default_text_model_id, default_image_model_id,
            default_video_model_id, api_timeout, log_level
        )
        VALUES (1, ?, ?, ?, 30, 'info')
        ON CONFLICT(id) DO UPDATE SET
            default_text_model_id=excluded.default_text_model_id,
            default_image_model_id=excluded.default_image_model_id,
            default_video_model_id=excluded.default_video_model_id
        """,
        (TEXT_MODEL_ID, IMAGE_MODEL_ID, VIDEO_MODEL_ID),
    )


def configure_database(db_path: Path, defaults: BailianDefaults) -> None:
    """在指定 SQLite 数据库中写入百炼 Provider、模型和默认设置。"""
    if not db_path.exists():
        raise RuntimeError(f"数据库不存在：{db_path}")
    with sqlite3.connect(str(db_path)) as conn:
        upsert_provider(conn, defaults)
        upsert_model(conn, model_id=TEXT_MODEL_ID, name=defaults.text_model, category="text")
        upsert_model(conn, model_id=IMAGE_MODEL_ID, name=defaults.image_model, category="image")
        upsert_model(conn, model_id=VIDEO_MODEL_ID, name=defaults.video_model, category="video")
        upsert_model_settings(conn)
        conn.commit()


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(description="Configure local SQLite defaults for Alibaba Bailian.")
    parser.add_argument(
        "--db",
        action="append",
        default=[],
        help="SQLite 数据库路径；可重复传入。默认使用 backend/jellyfish.db。",
    )
    parser.add_argument(
        "--env",
        action="append",
        default=[],
        help="环境文件路径；可重复传入。默认读取 backend/.env 与 ../front/.env。",
    )
    return parser


def main() -> None:
    """命令行入口：读取环境、写入数据库并输出脱敏摘要。"""
    parser = build_parser()
    args = parser.parse_args()
    backend_root = Path(__file__).resolve().parents[1]
    repo_root = backend_root.parent
    env_paths = [Path(item).resolve() for item in args.env] or [
        backend_root / ".env",
        repo_root / "front" / ".env",
    ]
    db_paths = [Path(item).resolve() for item in args.db] or [backend_root / "jellyfish.db"]

    defaults = build_defaults(load_env(env_paths))
    for db_path in db_paths:
        configure_database(db_path, defaults)
        print(
            "configured",
            db_path,
            f"text_model={defaults.text_model}",
            f"image_model={defaults.image_model}",
            f"video_model={defaults.video_model}",
            f"api_key_len={len(defaults.api_key)}",
        )


if __name__ == "__main__":
    main()
