"""인재 추천 API 라우트"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from ..services import (
    TalentRecommendationService,
    get_service,
    FilterOptions,
    RecommendationResponse
)

router = APIRouter(prefix="/api", tags=["recommend"])


class RecommendRequest(BaseModel):
    """추천 요청 모델"""
    query: str
    filters: Optional[FilterOptions] = None
    top_k: int = 5


@router.post("/recommend", response_model=RecommendationResponse)
def recommend_talents(
    request: RecommendRequest,
    service: TalentRecommendationService = Depends(get_service)
) -> RecommendationResponse:
    """
    자연어 기반 인재 추천 API

    - **query**: 포지션 요구사항 (자연어)
    - **filters**: 필터 옵션 (부서, 직급, 직렬 등)
    - **top_k**: 추천 인원 수 (기본값: 5)
    """
    try:
        result = service.recommend(
            query=request.query,
            filters=request.filters,
            top_k=request.top_k
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"추천 처리 중 오류 발생: {str(e)}")
