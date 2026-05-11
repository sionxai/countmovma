"""
encoder.py — FFmpeg stdin 파이프를 통한 영상 인코딩
RGBA 프레임을 FFmpeg에 전달하고 포맷별 출력 파일을 생성한다.
"""
from __future__ import annotations
import io
import os
import subprocess
import tempfile
import threading
from typing import Iterator
import zipfile
import numpy as np
from .config import OutputConfig, ensure_zip_path


def _ensure_dir(path: str) -> None:
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)


def _build_ffmpeg_cmd(
    cfg: OutputConfig,
    png_sequence_dir: str | None = None,
) -> list[str]:
    """출력 포맷에 따른 FFmpeg 명령어 생성"""
    output_path = ensure_zip_path(cfg.path) if cfg.format == "png_sequence" else cfg.path
    _ensure_dir(output_path)

    input_args = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{cfg.width}x{cfg.height}",
        "-pix_fmt", "rgba",
        "-r", str(cfg.fps),
        "-i", "pipe:0",
    ]

    if cfg.format == "prores4444":
        output_args = [
            "-vcodec", "prores_ks",
            "-profile:v", "4444",
            "-pix_fmt", "yuva444p10le",
            "-vendor", "apl0",
            "-bits_per_mb", "8000",
            cfg.path,
        ]
    elif cfg.format == "h264":
        output_args = [
            "-vcodec", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "18",
            "-preset", "fast",
            cfg.path,
        ]
    elif cfg.format == "png_sequence":
        seq_dir = png_sequence_dir or os.path.splitext(output_path)[0]
        os.makedirs(seq_dir, exist_ok=True)
        seq_path = os.path.join(seq_dir, "frame_%04d.png")
        output_args = [
            "-vcodec", "png",
            "-pix_fmt", "rgba",
            "-start_number", "1",
            seq_path,
        ]
    else:
        raise ValueError(f"지원하지 않는 포맷: {cfg.format}")

    return input_args + output_args


def _zip_png_sequence(src_dir: str, dst_zip: str) -> str:
    """Zip PNG files from src_dir into frame_0001.png, frame_0002.png, ..."""
    dst_zip = ensure_zip_path(dst_zip)
    _ensure_dir(dst_zip)

    png_paths = sorted(
        os.path.join(src_dir, name)
        for name in os.listdir(src_dir)
        if name.lower().endswith(".png")
    )
    if not png_paths:
        raise RuntimeError("PNG 시퀀스 출력 파일이 생성되지 않았습니다.")

    with zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for index, png_path in enumerate(png_paths, start=1):
            zf.write(png_path, arcname=f"frame_{index:04d}.png")

    return dst_zip


class VideoEncoder:
    def __init__(self, cfg: OutputConfig):
        self.cfg = cfg
        self._proc: subprocess.Popen | None = None
        self._tmpdir: tempfile.TemporaryDirectory | None = None
        self._stderr_buffer = io.BytesIO()
        self._stderr_thread: threading.Thread | None = None

    def __enter__(self) -> "VideoEncoder":
        png_sequence_dir = None
        if self.cfg.format == "png_sequence":
            self.cfg.path = ensure_zip_path(self.cfg.path)
            self._tmpdir = tempfile.TemporaryDirectory()
            png_sequence_dir = self._tmpdir.name

        cmd = _build_ffmpeg_cmd(self.cfg, png_sequence_dir=png_sequence_dir)
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        except Exception:
            self._cleanup_tmpdir()
            raise

        self._stderr_thread = threading.Thread(target=self._drain_stderr, daemon=True)
        self._stderr_thread.start()
        return self

    def _drain_stderr(self) -> None:
        """Drain FFmpeg stderr so its pipe cannot block encoding."""
        if self._proc is None or self._proc.stderr is None:
            return

        try:
            self._stderr_buffer.write(self._proc.stderr.read())
        except Exception:
            pass

    def write_frame(self, frame: np.ndarray) -> None:
        """RGBA numpy 배열 프레임을 FFmpeg에 전송"""
        if self._proc is None or self._proc.stdin is None:
            raise RuntimeError("인코더가 시작되지 않았습니다.")
        self._proc.stdin.write(frame.astype(np.uint8).tobytes())

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if self._proc:
                try:
                    if self._proc.stdin and not self._proc.stdin.closed:
                        self._proc.stdin.close()
                except Exception:
                    pass
                self._proc.wait()
                if self._stderr_thread is not None:
                    self._stderr_thread.join()
                if self._proc.returncode != 0 and exc_type is None:
                    stderr_out = self._stderr_buffer.getvalue()
                    raise RuntimeError(
                        f"FFmpeg 오류 (코드 {self._proc.returncode}):\n"
                        f"{stderr_out.decode('utf-8', errors='replace')}"
                    )

                if (
                    self.cfg.format == "png_sequence"
                    and exc_type is None
                    and self._proc.returncode == 0
                ):
                    if self._tmpdir is None:
                        raise RuntimeError("PNG 시퀀스 임시 디렉터리가 없습니다.")
                    self.cfg.path = _zip_png_sequence(self._tmpdir.name, self.cfg.path)
        finally:
            self._cleanup_tmpdir()

    def _cleanup_tmpdir(self) -> None:
        if self._tmpdir is not None:
            self._tmpdir.cleanup()
            self._tmpdir = None


def render_video(
    cfg: OutputConfig,
    frame_iter: Iterator[np.ndarray],
    total_frames: int,
    progress_callback=None,
) -> None:
    """
    frame_iter에서 프레임을 받아 영상으로 인코딩한다.
    progress_callback(current, total) 으로 진행률을 전달한다.
    """
    with VideoEncoder(cfg) as enc:
        for i, frame in enumerate(frame_iter):
            enc.write_frame(frame)
            if progress_callback:
                progress_callback(i + 1, total_frames)
