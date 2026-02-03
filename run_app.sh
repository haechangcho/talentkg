#!/bin/bash
# TalentKG Streamlit 앱 실행 스크립트

echo "🚀 TalentKG Streamlit 앱을 시작합니다..."
echo "📍 앱 주소: http://localhost:8501"
echo ""
echo "⚠️  주의: API 서버가 먼저 실행되어 있어야 합니다."
echo "   API 서버 실행: ./run_api.sh"
echo ""

# 가상환경 활성화
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Streamlit 앱 실행
streamlit run webapp/app.py --server.port 8501
