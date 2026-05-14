#!/usr/bin/env python3
"""Produce local Midnight Orbit episode videos and attach them to each app.

The script is intentionally idempotent: it rewrites the deterministic media
outputs, then upserts the same demo project records so an interrupted run can be
continued safely.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
DEMO_ROOT = ROOT / "docs" / "demo-assets" / "midnight-orbit"
ASSET_ROOT = DEMO_ROOT / "assets"
OUTPUT_ROOT = DEMO_ROOT / "output" / "videos"
CLIP_ROOT = OUTPUT_ROOT / "clips"
HUOBAO_STATIC_ROOT = ROOT / "external" / "huobao-drama" / "data" / "static"
HUOBAO_PUBLIC_DIR = HUOBAO_STATIC_ROOT / "filmcreator" / "midnight-orbit"
ROOT_OUTPUT_DIR = ROOT / "backend" / "generated_outputs" / "midnight-orbit"
WAAO_PUBLIC_BASE = os.environ.get(
    "FILMCREATOR_PUBLIC_VIDEO_BASE",
    "http://127.0.0.1:18741/static/filmcreator/midnight-orbit",
).rstrip("/")
FONT_FILE = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


@dataclass(frozen=True)
class ClipSpec:
    """Defines one source segment inside an episode render."""

    source: Path
    title: str
    subtitle: str
    duration: int


@dataclass(frozen=True)
class EpisodeSpec:
    """Defines the repeatable render plan for one demo episode."""

    number: int
    title: str
    summary: str
    clips: tuple[ClipSpec, ...]


@dataclass(frozen=True)
class RenderedEpisode:
    """Holds the filesystem and browser-visible outputs for one episode."""

    spec: EpisodeSpec
    output_path: Path
    huobao_relative_url: str
    public_url: str
    clip_paths: tuple[Path, ...]
    duration_seconds: int


def run_command(args: list[str]) -> None:
    """Run a subprocess and surface a compact error if ffmpeg/mysql fails."""

    try:
        subprocess.run(args, cwd=ROOT, check=True, text=True)
    except subprocess.CalledProcessError as exc:
        command_preview = " ".join(args[:8])
        raise RuntimeError(f"Command failed ({exc.returncode}): {command_preview}") from exc


def run_command_capture(args: list[str]) -> str:
    """Run a subprocess and return stdout for small metadata queries."""

    result = subprocess.run(args, cwd=ROOT, check=True, text=True, capture_output=True)
    return result.stdout.strip()


def quote_drawtext(value: str) -> str:
    """Escape text for ffmpeg drawtext filter arguments."""

    return (
        value.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
    )


def is_video_file(path: Path) -> bool:
    """Return whether an asset should be treated as a moving source."""

    return path.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv"}


def build_episode_specs() -> tuple[EpisodeSpec, ...]:
    """Create the fixed three-episode production plan from checked-in assets."""

    images = ASSET_ROOT / "images"
    videos = ASSET_ROOT / "videos"
    return (
        EpisodeSpec(
            number=1,
            title="Neon Rain",
            summary="Lin Che hears the midnight warning as the silver watch starts running backward.",
            clips=(
                ClipSpec(videos / "city-at-night.webm", "EP 01  Neon Rain", "The old city goes quiet at 00:17.", 6),
                ClipSpec(images / "old-room-panorama.jpg", "Archive Room", "Static on the monitor repeats one warning.", 6),
                ClipSpec(images / "neon-rain-street-1948.jpg", "Do Not Look Up", "The watch reveals the first clue.", 6),
            ),
        ),
        EpisodeSpec(
            number=2,
            title="Second Moon",
            summary="Zhou Lan sees a train-shaped light above the abandoned observatory.",
            clips=(
                ClipSpec(images / "vlt-twilight.jpg", "EP 02  Second Moon", "The antenna wakes in the rain.", 6),
                ClipSpec(videos / "raindrops-window.webm", "Signal Split", "Two rooms hear the same impossible sound.", 6),
                ClipSpec(images / "rainy-night-kolkata.jpg", "The Observatory", "A second moon crosses the city grid.", 6),
            ),
        ),
        EpisodeSpec(
            number=3,
            title="Memory Rail",
            summary="The seventh rail slows, and the city recovers the memories it tried to bury.",
            clips=(
                ClipSpec(images / "old-room-panorama.jpg", "EP 03  Memory Rail", "A photograph carries Lin Che's name.", 6),
                ClipSpec(videos / "city-at-night.webm", "Frozen City", "Rain hangs still while the rail passes overhead.", 6),
                ClipSpec(images / "vlt-twilight.jpg", "Send A Reply", "The watch becomes a transmitter.", 6),
            ),
        ),
    )


def build_video_filter(title: str, subtitle: str) -> str:
    """Build a vertical 9:16 filtergraph with stable caption overlays."""

    font = str(FONT_FILE if FONT_FILE.exists() else Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    common = "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,format=yuv420p"
    title_filter = (
        "drawtext="
        f"fontfile='{font}':"
        f"text='{quote_drawtext(title)}':"
        "x=(w-text_w)/2:y=h-230:"
        "fontsize=44:fontcolor=white:"
        "box=1:boxcolor=black@0.55:boxborderw=22"
    )
    subtitle_filter = (
        "drawtext="
        f"fontfile='{font}':"
        f"text='{quote_drawtext(subtitle)}':"
        "x=(w-text_w)/2:y=h-140:"
        "fontsize=25:fontcolor=white:"
        "box=1:boxcolor=black@0.45:boxborderw=16"
    )
    return ",".join([common, title_filter, subtitle_filter])


def render_clip(spec: ClipSpec, output_path: Path) -> None:
    """Render one normalized 720x1280 H.264/AAC segment."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    input_args = ["-stream_loop", "-1"] if is_video_file(spec.source) else ["-loop", "1"]
    args = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        *input_args,
        "-t",
        str(spec.duration),
        "-i",
        str(spec.source),
        "-f",
        "lavfi",
        "-t",
        str(spec.duration),
        "-i",
        "anullsrc=r=48000:cl=stereo",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        build_video_filter(spec.title, spec.subtitle),
        "-r",
        "24",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-shortest",
        "-movflags",
        "+faststart",
        str(output_path),
    ]
    run_command(args)


def concat_clips(clip_paths: Iterable[Path], output_path: Path) -> None:
    """Concatenate already-normalized clips into one playable episode file."""

    list_path = output_path.with_suffix(".concat.txt")
    lines = [f"file '{clip.resolve()}'" for clip in clip_paths]
    list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        run_command(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_path),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )
    finally:
        list_path.unlink(missing_ok=True)


def probe_duration_seconds(path: Path) -> int:
    """Read rounded media duration with ffprobe for DB metadata."""

    value = run_command_capture(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    return int(round(float(value or "0")))


def render_episodes() -> tuple[RenderedEpisode, ...]:
    """Render all episode videos and copy browser-visible files for each app."""

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    CLIP_ROOT.mkdir(parents=True, exist_ok=True)
    HUOBAO_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    ROOT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rendered: list[RenderedEpisode] = []
    for episode in build_episode_specs():
        clip_paths: list[Path] = []
        for clip_index, clip in enumerate(episode.clips, start=1):
            clip_output = CLIP_ROOT / f"episode-{episode.number:02d}-clip-{clip_index:02d}.mp4"
            render_clip(clip, clip_output)
            clip_paths.append(clip_output)

        episode_output = OUTPUT_ROOT / f"midnight-orbit-episode-{episode.number:02d}.mp4"
        concat_clips(clip_paths, episode_output)

        public_name = f"episode-{episode.number:02d}.mp4"
        shutil.copy2(episode_output, HUOBAO_PUBLIC_DIR / public_name)
        shutil.copy2(episode_output, ROOT_OUTPUT_DIR / public_name)
        for clip_path in clip_paths:
            shutil.copy2(clip_path, HUOBAO_PUBLIC_DIR / clip_path.name)

        rendered.append(
            RenderedEpisode(
                spec=episode,
                output_path=episode_output,
                huobao_relative_url=f"static/filmcreator/midnight-orbit/{public_name}",
                public_url=f"{WAAO_PUBLIC_BASE}/{public_name}",
                clip_paths=tuple(clip_paths),
                duration_seconds=probe_duration_seconds(episode_output),
            )
        )
    return tuple(rendered)


def upsert_root_database(rendered: tuple[RenderedEpisode, ...]) -> None:
    """Attach rendered episode outputs to the root Jellyfish SQLite database."""

    db_path = ROOT / "backend" / "jellyfish.db"
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    novel_text = (DEMO_ROOT / "novel.md").read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as con:
        cur = con.cursor()
        stats = {"episodes": len(rendered), "videos": len(rendered), "source": "ffmpeg-local-demo"}
        cur.execute(
            """
            insert into projects (
                id, name, description, style, visual_style, seed, unify_style,
                progress, default_video_ratio, stats, created_at, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            on conflict(id) do update set
                name=excluded.name,
                description=excluded.description,
                style=excluded.style,
                visual_style=excluded.visual_style,
                progress=excluded.progress,
                default_video_ratio=excluded.default_video_ratio,
                stats=excluded.stats,
                updated_at=excluded.updated_at
            """,
            (
                "filmcreator-midnight-orbit",
                "午夜轨道",
                "阿里百炼配置下的本地 ffmpeg 竖屏成片验证项目。",
                "动漫科幻",
                "动漫",
                20260515,
                1,
                100,
                "9:16",
                json.dumps(stats, ensure_ascii=False),
                now,
                now,
            ),
        )

        for item in rendered:
            episode = item.spec
            chapter_id = f"filmcreator-midnight-orbit-ch{episode.number:02d}"
            file_id = f"filmcreator-midnight-orbit-video-{episode.number:02d}"
            shot_id = f"filmcreator-midnight-orbit-shot-{episode.number:02d}"
            storage_key = f"generated_outputs/midnight-orbit/episode-{episode.number:02d}.mp4"

            cur.execute(
                """
                insert into chapters (
                    id, project_id, "index", title, summary, raw_text,
                    condensed_text, storyboard_count, status, created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                on conflict(id) do update set
                    title=excluded.title,
                    summary=excluded.summary,
                    raw_text=excluded.raw_text,
                    condensed_text=excluded.condensed_text,
                    storyboard_count=excluded.storyboard_count,
                    status=excluded.status,
                    updated_at=excluded.updated_at
                """,
                (
                    chapter_id,
                    "filmcreator-midnight-orbit",
                    episode.number,
                    f"第 {episode.number} 集：{episode.title}",
                    episode.summary,
                    novel_text,
                    episode.summary,
                    len(episode.clips),
                    "done",
                    now,
                    now,
                ),
            )
            cur.execute(
                """
                insert into files (id, type, name, thumbnail, tags, storage_key, created_at, updated_at)
                values (?, ?, ?, ?, ?, ?, ?, ?)
                on conflict(id) do update set
                    name=excluded.name,
                    tags=excluded.tags,
                    storage_key=excluded.storage_key,
                    updated_at=excluded.updated_at
                """,
                (
                    file_id,
                    "video",
                    f"午夜轨道 第 {episode.number} 集",
                    "",
                    json.dumps(["midnight-orbit", "episode", "ffmpeg"], ensure_ascii=False),
                    storage_key,
                    now,
                    now,
                ),
            )
            cur.execute(
                """
                insert into shots (
                    id, chapter_id, "index", title, thumbnail, status,
                    skip_extraction, last_extracted_at, script_excerpt,
                    generated_video_file_id, created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                on conflict(id) do update set
                    title=excluded.title,
                    status=excluded.status,
                    skip_extraction=excluded.skip_extraction,
                    last_extracted_at=excluded.last_extracted_at,
                    script_excerpt=excluded.script_excerpt,
                    generated_video_file_id=excluded.generated_video_file_id,
                    updated_at=excluded.updated_at
                """,
                (
                    shot_id,
                    chapter_id,
                    1,
                    f"{episode.title} 成片镜头",
                    "",
                    "ready",
                    1,
                    now,
                    episode.summary,
                    file_id,
                    now,
                    now,
                ),
            )
            cur.execute(
                """
                insert into shot_details (
                    id, camera_shot, angle, movement, scene_id, duration,
                    override_video_ratio, mood_tags, atmosphere, follow_atmosphere,
                    has_bgm, vfx_type, vfx_note, description, action_beats,
                    prompt_template_id, first_frame_prompt, last_frame_prompt,
                    key_frame_prompt, created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                on conflict(id) do update set
                    duration=excluded.duration,
                    override_video_ratio=excluded.override_video_ratio,
                    mood_tags=excluded.mood_tags,
                    atmosphere=excluded.atmosphere,
                    description=excluded.description,
                    action_beats=excluded.action_beats,
                    updated_at=excluded.updated_at
                """,
                (
                    shot_id,
                    "LS",
                    "EYE_LEVEL",
                    "STATIC",
                    None,
                    item.duration_seconds,
                    "9:16",
                    json.dumps(["悬疑", "雨夜", "记忆轨道"], ensure_ascii=False),
                    "雨夜霓虹、冷蓝与暖橙对比、轻微颗粒感。",
                    1,
                    0,
                    "NONE",
                    "",
                    episode.summary,
                    json.dumps([clip.subtitle for clip in episode.clips], ensure_ascii=False),
                    None,
                    episode.clips[0].subtitle,
                    episode.clips[-1].subtitle,
                    episode.summary,
                    now,
                    now,
                ),
            )
            cur.execute(
                """
                insert into timeline_clips (id, type, source_id, label, start, "end", track)
                values (?, ?, ?, ?, ?, ?, ?)
                on conflict(id) do update set
                    source_id=excluded.source_id,
                    label=excluded.label,
                    "end"=excluded."end",
                    track=excluded.track
                """,
                (
                    f"filmcreator-midnight-orbit-timeline-{episode.number:02d}",
                    "video",
                    file_id,
                    f"午夜轨道 E{episode.number:02d}",
                    0,
                    item.duration_seconds,
                    episode.number,
                ),
            )
        con.commit()


def upsert_huobao_database(rendered: tuple[RenderedEpisode, ...]) -> None:
    """Attach rendered episode outputs to Huobao Drama's SQLite data model."""

    db_path = ROOT / "external" / "huobao-drama" / "data" / "huobao_drama.db"
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    novel_text = (DEMO_ROOT / "novel.md").read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as con:
        cur = con.cursor()
        drama_id = cur.execute("select id from dramas order by id limit 1").fetchone()
        if drama_id is None:
            cur.execute(
                """
                insert into dramas (title, description, genre, style, total_episodes, total_duration, status, created_at, updated_at)
                values (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("午夜轨道", "本地 ffmpeg 成片验证剧集。", "都市科幻", "anime", len(rendered), 0, "completed", now, now),
            )
            drama_id_value = int(cur.lastrowid)
        else:
            drama_id_value = int(drama_id[0])

        total_duration = sum(item.duration_seconds for item in rendered)
        cur.execute(
            """
            update dramas
            set total_episodes=?, total_duration=?, status=?, updated_at=?
            where id=?
            """,
            (len(rendered), total_duration, "completed", now, drama_id_value),
        )

        for item in rendered:
            episode = item.spec
            existing = cur.execute(
                "select id from episodes where drama_id=? and episode_number=? order by id limit 1",
                (drama_id_value, episode.number),
            ).fetchone()
            if existing is None:
                cur.execute(
                    """
                    insert into episodes (
                        drama_id, episode_number, title, content, script_content,
                        description, duration, status, video_url, created_at, updated_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        drama_id_value,
                        episode.number,
                        f"第{episode.number}集：{episode.title}",
                        novel_text,
                        novel_text,
                        episode.summary,
                        item.duration_seconds,
                        "completed",
                        item.huobao_relative_url,
                        now,
                        now,
                    ),
                )
                episode_id = int(cur.lastrowid)
            else:
                episode_id = int(existing[0])
                cur.execute(
                    """
                    update episodes
                    set title=?, description=?, duration=?, status=?, video_url=?, updated_at=?
                    where id=?
                    """,
                    (
                        f"第{episode.number}集：{episode.title}",
                        episode.summary,
                        item.duration_seconds,
                        "completed",
                        item.huobao_relative_url,
                        now,
                        episode_id,
                    ),
                )

            storyboard = cur.execute(
                "select id from storyboards where episode_id=? and storyboard_number=? order by id limit 1",
                (episode_id, 1),
            ).fetchone()
            storyboard_values = (
                episode_id,
                1,
                f"{episode.title} 成片",
                "旧城 / 天文台",
                "午夜",
                "LS",
                "EYE_LEVEL",
                "STATIC",
                episode.summary,
                episode.summary,
                "雨夜霓虹、城市记忆轨道、悬疑科幻竖屏成片。",
                item.duration_seconds,
                item.huobao_relative_url,
                item.huobao_relative_url,
                "compose_completed",
                now,
                now,
            )
            if storyboard is None:
                cur.execute(
                    """
                    insert into storyboards (
                        episode_id, storyboard_number, title, location, time,
                        shot_type, angle, movement, action, description,
                        video_prompt, duration, video_url, composed_video_url,
                        status, created_at, updated_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    storyboard_values,
                )
            else:
                cur.execute(
                    """
                    update storyboards
                    set title=?, location=?, time=?, shot_type=?, angle=?, movement=?,
                        action=?, description=?, video_prompt=?, duration=?,
                        video_url=?, composed_video_url=?, status=?, updated_at=?
                    where id=?
                    """,
                    (
                        storyboard_values[2],
                        storyboard_values[3],
                        storyboard_values[4],
                        storyboard_values[5],
                        storyboard_values[6],
                        storyboard_values[7],
                        storyboard_values[8],
                        storyboard_values[9],
                        storyboard_values[10],
                        storyboard_values[11],
                        storyboard_values[12],
                        storyboard_values[13],
                        storyboard_values[14],
                        now,
                        int(storyboard[0]),
                    ),
                )

            merge = cur.execute(
                "select id from video_merges where episode_id=? and provider=? and model=? order by id limit 1",
                (episode_id, "ffmpeg", "local-midnight-orbit"),
            ).fetchone()
            scenes = json.dumps([item.huobao_relative_url], ensure_ascii=False)
            if merge is None:
                cur.execute(
                    """
                    insert into video_merges (
                        episode_id, drama_id, title, provider, model, status,
                        scenes, merged_url, duration, created_at, completed_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        episode_id,
                        drama_id_value,
                        f"午夜轨道 E{episode.number:02d}",
                        "ffmpeg",
                        "local-midnight-orbit",
                        "completed",
                        scenes,
                        item.huobao_relative_url,
                        item.duration_seconds,
                        now,
                        now,
                    ),
                )
            else:
                cur.execute(
                    """
                    update video_merges
                    set status=?, scenes=?, merged_url=?, duration=?, completed_at=?
                    where id=?
                    """,
                    ("completed", scenes, item.huobao_relative_url, item.duration_seconds, now, int(merge[0])),
                )
        con.commit()


def mysql_escape(value: str) -> str:
    """Escape a string literal for the constrained local mysql CLI update."""

    return value.replace("\\", "\\\\").replace("'", "\\'")


def run_waoowaoo_sql(sql: str) -> None:
    """Run SQL inside the local waoowaoo MySQL container when it is available."""

    password = os.environ.get("WAOOWAOO_MYSQL_ROOT_PASSWORD", "waoowaoo123")
    args = [
        "docker",
        "exec",
        "-i",
        "filmcreator-waoowaoo-mysql",
        "mysql",
        "-uroot",
        f"-p{password}",
        "waoowaoo",
    ]
    subprocess.run(args, input=sql, cwd=ROOT, check=True, text=True)


def upsert_waoowaoo_database(rendered: tuple[RenderedEpisode, ...]) -> None:
    """Attach rendered outputs to the local waoowaoo project tables."""

    now = datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    project_id = "filmcreator-midnight-orbit"
    novel_project_id = "filmcreator-midnight-orbit-novel"
    value_blocks: list[str] = []
    editor_blocks: list[str] = []

    for item in rendered:
        episode = item.spec
        episode_id = f"filmcreator-midnight-orbit-ep{episode.number}"
        project_data = json.dumps(
            {
                "version": 1,
                "source": "ffmpeg-local-demo",
                "episode": episode.number,
                "title": episode.title,
                "clips": [clip.name for clip in item.clip_paths],
            },
            ensure_ascii=False,
        )
        value_blocks.append(
            "('{id}','{novel}',{num},'{name}','{desc}','{novel_text}',NULL,NULL,'{now}','{now}',NULL)".format(
                id=mysql_escape(episode_id),
                novel=mysql_escape(novel_project_id),
                num=episode.number,
                name=mysql_escape(f"第{episode.number}集：{episode.title}"),
                desc=mysql_escape(episode.summary),
                novel_text=mysql_escape((DEMO_ROOT / "novel.md").read_text(encoding="utf-8")),
                now=mysql_escape(now),
            )
        )
        editor_blocks.append(
            "('{id}','{episode_id}','{data}','completed',NULL,'{url}','{now}','{now}')".format(
                id=mysql_escape(f"filmcreator-midnight-orbit-editor-ep{episode.number}"),
                episode_id=mysql_escape(episode_id),
                data=mysql_escape(project_data),
                url=mysql_escape(item.public_url),
                now=mysql_escape(now),
            )
        )

    episode_sql = ",\n".join(value_blocks)
    editor_sql = ",\n".join(editor_blocks)
    clip_urls = [
        f"{WAAO_PUBLIC_BASE}/{clip.name}"
        for item in rendered
        for clip in item.clip_paths
    ]
    panel_updates = "\n".join(
        "update novel_promotion_panels set videoUrl='{url}', videoGenerationMode='local-ffmpeg', updatedAt='{now}' "
        "where id='filmcreator-midnight-orbit-panel-{panel:02d}';".format(
            url=mysql_escape(clip_urls[index % len(clip_urls)]),
            now=mysql_escape(now),
            panel=index + 1,
        )
        for index in range(8)
    )

    sql = f"""
insert into novel_promotion_episodes
    (id, novelPromotionProjectId, episodeNumber, name, description, novelText, audioUrl, srtContent, createdAt, updatedAt, speakerVoices)
values
{episode_sql}
on duplicate key update
    name=values(name),
    description=values(description),
    novelText=values(novelText),
    updatedAt=values(updatedAt);

insert into video_editor_projects
    (id, episodeId, projectData, renderStatus, renderTaskId, outputUrl, createdAt, updatedAt)
values
{editor_sql}
on duplicate key update
    projectData=values(projectData),
    renderStatus=values(renderStatus),
    outputUrl=values(outputUrl),
    updatedAt=values(updatedAt);

update novel_promotion_projects
set videoModel='bailian::wan2.6-i2v-flash',
    analysisModel='bailian::qwen3.5-flash',
    audioModel='bailian::qwen3-tts-vd-2026-01-26',
    videoRatio='9:16',
    videoResolution='720p',
    lastEpisodeId='filmcreator-midnight-orbit-ep3',
    updatedAt='{mysql_escape(now)}'
where id='{mysql_escape(novel_project_id)}' or projectId='{mysql_escape(project_id)}';

{panel_updates}
"""
    run_waoowaoo_sql(sql)


def write_manifest(rendered: tuple[RenderedEpisode, ...]) -> None:
    """Write a human-readable output manifest for recovery and review."""

    lines = [
        "# Midnight Orbit Render Manifest",
        "",
        f"Updated: {datetime.now(timezone.utc).replace(microsecond=0).isoformat()}",
        "",
        "| Episode | Local file | Huobao URL | waoowaoo URL | Duration |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for item in rendered:
        lines.append(
            "| {num} | `{local}` | `{huobao}` | `{public}` | {duration}s |".format(
                num=item.spec.number,
                local=item.output_path.relative_to(ROOT),
                huobao=item.huobao_relative_url,
                public=item.public_url,
                duration=item.duration_seconds,
            )
        )
    lines.extend(
        [
            "",
            "Notes:",
            "- Files are generated with ffmpeg from checked-in demo assets.",
            "- Huobao serves the copied files under `/static/filmcreator/midnight-orbit/`.",
            "- waoowaoo stores HTTP video URLs so it does not require MinIO object insertion for this local smoke artifact.",
        ]
    )
    (OUTPUT_ROOT / "manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    """Run the full local production and database attachment workflow."""

    rendered = render_episodes()
    upsert_root_database(rendered)
    upsert_huobao_database(rendered)
    upsert_waoowaoo_database(rendered)
    write_manifest(rendered)
    for item in rendered:
        print(
            f"episode={item.spec.number} file={item.output_path.relative_to(ROOT)} "
            f"duration={item.duration_seconds}s huobao={item.huobao_relative_url}"
        )


if __name__ == "__main__":
    main()
