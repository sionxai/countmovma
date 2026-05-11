#!/bin/bash
# ═══════════════════════════════════════════════════════════
# countmov — 더블클릭으로 실행
# ═══════════════════════════════════════════════════════════

# 이 스크립트가 있는 디렉토리로 이동
cd "$(dirname "$0")"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  countmov — 숫자 애니메이션 생성기"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Python 확인
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3이 설치되어 있지 않습니다."
    echo "   brew install python3 으로 설치해주세요."
    echo ""
    read -p "아무 키나 누르면 종료..."
    exit 1
fi

# FFmpeg 확인
if ! command -v ffmpeg &> /dev/null; then
    echo "⚠️  FFmpeg가 설치되어 있지 않습니다."
    echo "   렌더링 기능을 사용하려면: brew install ffmpeg"
    echo ""
fi

# 필요한 패키지 설치 (없으면 자동 설치)
echo "📦 패키지 확인 중..."
python3 -c "import flask, pydantic, PIL, numpy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "📦 필요한 패키지를 설치합니다..."
    pip3 install flask pydantic pillow numpy --quiet
    echo "✅ 패키지 설치 완료"
fi
echo ""

# 이미 실행 중인 서버 종료
lsof -ti:7860 | xargs kill 2>/dev/null

# 서버 시작
echo "🚀 서버 시작 중... (포트 7860)"
echo ""

# 2초 후 브라우저 자동 열기
(sleep 2 && open "http://localhost:7860") &

# Flask 서버 실행
python3 web/app.py

echo ""
echo "서버가 종료되었습니다."
read -p "아무 키나 누르면 창을 닫습니다..."
