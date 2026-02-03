#!/bin/bash
# TalentKG 전체 서비스 실행 스크립트 (API + Streamlit)

echo "🚀 TalentKG 서비스를 시작합니다..."
echo ""

# 가상환경 활성화
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# API 서버 백그라운드 실행
echo "📡 API 서버 시작 중..."
uvicorn webapp.api.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!
echo "   API 서버 PID: $API_PID"
echo "   API 문서: http://localhost:8000/docs"

# API 서버가 준비될 때까지 대기
sleep 3

# Streamlit 앱 실행
echo ""
echo "🖥️  Streamlit 앱 시작 중..."
echo "   앱 주소: http://localhost:8501"
echo ""
streamlit run webapp/app.py --server.port 8501

# 종료 시 API 서버도 종료
echo ""
echo "🛑 서비스를 종료합니다..."
kill $API_PID 2>/dev/null
