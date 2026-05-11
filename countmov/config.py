"""
config.py — JSON 설정 파일의 Pydantic 데이터 모델
"""
from __future__ import annotations
import os
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


def ensure_zip_path(path: str) -> str:
    """Return a path that ends with .zip."""
    if path.lower().endswith(".zip"):
        return path

    root, ext = os.path.splitext(path)
    if ext:
        return f"{root}.zip"
    return f"{path}.zip"


class OutputConfig(BaseModel):
    path: str = "out/output.mov"
    format: Literal["prores4444", "h264", "png_sequence"] = "prores4444"
    width: int = Field(1920, ge=1)
    height: int = Field(1080, ge=1)
    fps: int = Field(60, ge=1, le=240)
    duration: float = Field(4.0, gt=0)
    bg_color: Optional[str] = None  # None = 투명(알파), "#000000" = 검정 등

    @model_validator(mode="after")
    def normalize_png_sequence_path(self) -> "OutputConfig":
        if self.format == "png_sequence":
            self.path = ensure_zip_path(self.path)
        return self


class Keyframe(BaseModel):
    t: float = Field(..., ge=0, description="시간(초)")
    v: float = Field(..., description="이 시점의 숫자 값")
    ease: str = Field("linear", description="다음 키프레임까지의 이징")
    pause: float = Field(0.0, ge=0, description="이 값에 도달 후 멈추는 시간(초)")


class JitterConfig(BaseModel):
    amount: float = Field(0, ge=0, description="±흔들림 범위")
    freq: float = Field(30, gt=0, description="흔들림 주파수(Hz)")


class ValueFormat(BaseModel):
    thousands: str = Field("", description="천단위 구분자 (예: ',')")
    prefix: str = Field("", description="앞에 붙는 문자 (예: '$')")
    suffix: str = Field("", description="뒤에 붙는 문자 (예: '%')")
    decimals: int = Field(0, ge=0, description="소수점 자리수")


class ValueConfig(BaseModel):
    keyframes: list[Keyframe] = Field(..., min_length=2)
    jitter: JitterConfig = Field(default_factory=JitterConfig)
    format: ValueFormat = Field(default_factory=ValueFormat)

    @field_validator("keyframes")
    @classmethod
    def keyframes_sorted(cls, v: list[Keyframe]) -> list[Keyframe]:
        return sorted(v, key=lambda k: k.t)


class StyleConfig(BaseModel):
    font: str = Field("fonts/Inter-Bold.ttf", description="폰트 파일 경로")
    size: int = Field(240, ge=1)
    color: str = Field("#FFFFFF")
    align: Literal["left", "center", "right"] = "center"
    position: list[float] = Field(default_factory=lambda: [0.5, 0.5],
                                  description="[x, y] 비율 (0.0~1.0) 또는 픽셀")
    position_mode: Literal["ratio", "pixel"] = "ratio"


class GlowEffect(BaseModel):
    enabled: bool = False
    radius: int = Field(12, ge=0)
    intensity: float = Field(0.6, ge=0, le=1)


class ShakeEffect(BaseModel):
    enabled: bool = False
    amount: float = Field(0, ge=0)
    freq: float = Field(10, gt=0)


class BlurEffect(BaseModel):
    enabled: bool = False
    radius: float = Field(2.0, ge=0)


class EffectsConfig(BaseModel):
    glow: GlowEffect = Field(default_factory=GlowEffect)
    shake: ShakeEffect = Field(default_factory=ShakeEffect)
    blur: BlurEffect = Field(default_factory=BlurEffect)


class CountmovConfig(BaseModel):
    output: OutputConfig = Field(default_factory=OutputConfig)
    value: ValueConfig
    style: StyleConfig = Field(default_factory=StyleConfig)
    effects: EffectsConfig = Field(default_factory=EffectsConfig)

    @classmethod
    def from_json(cls, path: str) -> "CountmovConfig":
        import json
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> "CountmovConfig":
        return cls(**data)
