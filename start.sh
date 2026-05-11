#!/bin/bash
# countmov UI 서버 실행 스크립트

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "========================================"
echo "  countmov — 숫자 애니메이션 생성기"
echo "========================================"
echo ""

# Python 확인
if ! command -v python3 &>/dev/null; then
  echo "[오류] Python 3가 설치되어 있지 않습니다."
  exit 1
fi

# FFmpeg 확인
if ! command -v ffmpeg &>/dev/null; then
  echo "[경고] FFmpeg가 설치되어 있지 않습니다."
  echo "  macOS: brew install ffmpeg"
  echo "  Ubuntu: sudo apt install ffmpeg"
  echo ""
fi

# 의존성 설치 확인
python3 -c "import flask, pydantic, PIL, numpy" 2>/dev/null
if [ $? -ne 0 ]; then
  echo "의존성 패키지 설치 중..."
  pip3 install flask pydantic pillow numpy 2>/dev/null || \
  pip install flask pydantic pillow numpy
  echo ""
fi

# out 디렉토리 생성
mkdir -p "$SCRIPT_DIR/out"

echo "서버 시작 중..."
echo "브라우저에서 열기: http://localhost:7860"
echo "(종료: Ctrl+C)"
echo ""

python3 "$SCRIPT_DIR/web/app.py"
