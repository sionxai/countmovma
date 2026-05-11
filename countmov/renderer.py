"""
renderer.py — Pillow 기반 프레임 렌더러
각 프레임을 RGBA numpy 배열로 반환한다.
"""
from __future__ import annotations
import os
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from .config import CountmovConfig, StyleConfig, EffectsConfig
from .timeline import Timeline


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    """#RRGGBB 또는 #RRGGBBAA → (R, G, B, A)"""
    h = hex_color.lstrip("#")
    if len(h) == 6:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return r, g, b, alpha
    elif len(h) == 8:
        r, g, b, a = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
        return r, g, b, a
    raise ValueError(f"잘못된 색상 코드: {hex_color}")


def _text_anchor(align: str) -> str:
    """Pillow text anchor for horizontal alignment with vertical middle."""
    return {
        "left": "lm",
        "center": "mm",
        "right": "rm",
    }.get(align, "mm")


def _shake_offset(t: float, amount: float, freq: float, base_seed: int = 0) -> tuple[float, float]:
    """Return deterministic per-frequency-slot shake offset."""
    if freq <= 0:
        return 0.0, 0.0

    slot = int(t * freq)
    rng = random.Random(base_seed ^ slot)
    return rng.uniform(-amount, amount), rng.uniform(-amount, amount)


def _load_font(font_path: str, size: int) -> ImageFont.FreeTypeFont:
    """폰트 로드. 없으면 기본 폰트 사용."""
    # 프로젝트 루트 기준 경로 시도
    candidates = [
        font_path,
        os.path.join(os.path.dirname(__file__), "..", font_path),
        os.path.join(os.path.dirname(__file__), "..", "fonts", os.path.basename(font_path)),
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass

    # 시스템 폰트 fallback
    system_fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for sf in system_fonts:
        if os.path.exists(sf):
            try:
                return ImageFont.truetype(sf, size)
            except Exception:
                pass

    return ImageFont.load_default()


class FrameRenderer:
    def __init__(self, config: CountmovConfig, timeline: Timeline):
        self.config = config
        self.timeline = timeline
        self.width = config.output.width
        self.height = config.output.height
        self._font = _load_font(config.style.font, config.style.size)
        self._font_color = _hex_to_rgba(config.style.color)

        # 배경색 설정
        if config.output.bg_color:
            self._bg_color = _hex_to_rgba(config.output.bg_color)
        else:
            self._bg_color = (0, 0, 0, 0)  # 투명

    def render_frame(self, t: float) -> np.ndarray:
        """시간 t에서의 프레임을 RGBA numpy 배열로 반환"""
        value = self.timeline.value_at(t)
        text = self.timeline.format_value(value)

        # 기본 캔버스 (RGBA)
        img = Image.new("RGBA", (self.width, self.height), self._bg_color)

        # 텍스트 위치 계산
        x, y = self._calc_position(text)

        # 쉐이크 효과
        if self.config.effects.shake.enabled and self.config.effects.shake.amount > 0:
            shake = self.config.effects.shake
            dx, dy = _shake_offset(t, shake.amount, shake.freq)
            x += dx
            y += dy

        # 글로우 효과
        if self.config.effects.glow.enabled:
            img = self._apply_glow(img, text, x, y)
        else:
            draw = ImageDraw.Draw(img)
            anchor = _text_anchor(self.config.style.align)
            draw.text((x, y), text, font=self._font,
                      fill=self._font_color, anchor=anchor)

        # 블러 효과
        if self.config.effects.blur.enabled and self.config.effects.blur.radius > 0:
            img = img.filter(ImageFilter.GaussianBlur(self.config.effects.blur.radius))

        return np.array(img)

    def _calc_position(self, text: str) -> tuple[float, float]:
        """텍스트 중심 좌표 계산"""
        style = self.config.style
        pos = style.position

        if style.position_mode == "ratio":
            x = pos[0] * self.width
            y = pos[1] * self.height
        else:
            x, y = pos[0], pos[1]

        return x, y

    def _apply_glow(self, base: Image.Image, text: str, x: float, y: float) -> Image.Image:
        """글로우 레이어를 합성한다"""
        glow = self.config.effects.glow
        r, g, b, a = self._font_color

        # 글로우 레이어 (흐린 텍스트)
        glow_layer = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_layer)
        glow_alpha = int(a * glow.intensity)
        anchor = _text_anchor(self.config.style.align)
        glow_draw.text((x, y), text, font=self._font,
                       fill=(r, g, b, glow_alpha), anchor=anchor)
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(glow.radius))

        # 원본 텍스트 레이어
        text_layer = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        text_draw = ImageDraw.Draw(text_layer)
        text_draw.text((x, y), text, font=self._font,
                       fill=self._font_color, anchor=anchor)

        # 합성: base → glow → text
        result = Image.alpha_composite(base, glow_layer)
        result = Image.alpha_composite(result, text_layer)
        return result
