"""FastAPI 메인 애플리케이션"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import recommend_router, employees_router
from ..utils import close_driver


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 생명주기 관리"""
    # 시작 시
    yield
    # 종료 시
    close_driver()


app = FastAPI(
    title="TalentKG API",
    description="시청 인재 추천 시스템 API - GraphRAG 기반 인재 검색 및 추천",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 설정 (Streamlit 프론트엔드 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(recommend_router)
app.include_router(employees_router)


@app.get("/")
async def root():
    """API 루트 엔드포인트"""
    return {
        "service": "TalentKG API",
        "version": "1.0.0",
        "description": "시청 인재 추천 시스템",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {"status": "healthy"}
