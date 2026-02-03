#!/bin/bash
# TalentKG API 서버 실행 스크립트

echo "🚀 TalentKG API 서버를 시작합니다..."
echo "📍 API 문서: http://localhost:8000/docs"
echo ""

# 가상환경 활성화
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# API 서버 실행
uvicorn webapp.api.main:app --reload --host 0.0.0.0 --port 8000
