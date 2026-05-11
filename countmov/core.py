"""
core.py — 렌더링 파이프라인 통합
config → timeline → renderer → encoder
"""
from __future__ import annotations
import time
from .config import CountmovConfig
from .timeline import Timeline
from .renderer import FrameRenderer
from .encoder import render_video


def render(config: CountmovConfig, progress_callback=None) -> str:
    """
    설정을 받아 영상을 렌더링하고 출력 경로를 반환한다.
    progress_callback(current_frame, total_frames, elapsed_sec)
    """
    cfg = config.output
    total_frames = int(cfg.duration * cfg.fps)

    timeline = Timeline(config.value, cfg.duration)
    renderer = FrameRenderer(config, timeline)

    start_time = time.time()

    def _frame_iter():
        for i in range(total_frames):
            t = i / cfg.fps
            yield renderer.render_frame(t)

    def _progress(current, total):
        if progress_callback:
            elapsed = time.time() - start_time
            progress_callback(current, total, elapsed)

    render_video(cfg, _frame_iter(), total_frames, _progress)
    return cfg.path
