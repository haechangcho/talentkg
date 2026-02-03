"""직원 관련 API 라우트"""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from ..services import (
    TalentRecommendationService,
    get_service,
    FilterOptions,
    EmployeeSummary,
    EmployeeDetail
)

router = APIRouter(prefix="/api", tags=["employees"])


class EmployeeListResponse(BaseModel):
    """직원 목록 응답 모델"""
    total: int
    employees: List[EmployeeSummary]


class DepartmentListResponse(BaseModel):
    """부서 목록 응답 모델"""
    departments: List[str]


class SkillListResponse(BaseModel):
    """역량 목록 응답 모델"""
    skills: List[str]


class StatsResponse(BaseModel):
    """통계 응답 모델"""
    total_employees: int
    total_departments: int
    total_skills: int
    avg_tenure_years: float
    avg_performance_score: float


@router.get("/employees", response_model=EmployeeListResponse)
def list_employees(
    department: Optional[str] = Query(None, description="부서명"),
    position: Optional[str] = Query(None, description="직급"),
    job_series: Optional[str] = Query(None, description="직렬"),
    min_tenure: Optional[int] = Query(None, description="최소 근속연수"),
    min_score: Optional[float] = Query(None, description="최소 성과점수"),
    skills: Optional[str] = Query(None, description="필요 역량 (쉼표로 구분)"),
    service: TalentRecommendationService = Depends(get_service)
) -> EmployeeListResponse:
    """
    직원 목록 조회 API (필터링 지원)

    - **department**: 부서명
    - **position**: 직급 (예: 6급)
    - **job_series**: 직렬 (예: 토목)
    - **min_tenure**: 최소 근속연수
    - **min_score**: 최소 성과점수
    - **skills**: 필요 역량 (쉼표로 구분)
    """
    try:
        filters = FilterOptions(
            departments=[department] if department else None,
            min_position=position,
            job_series=[job_series] if job_series else None,
            min_tenure=min_tenure,
            min_score=min_score,
            required_skills=skills.split(",") if skills else None
        )

        employees = service.search_employees(filters)
        return EmployeeListResponse(
            total=len(employees),
            employees=employees
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"직원 조회 중 오류 발생: {str(e)}")


@router.get("/employees/{employee_id}", response_model=EmployeeDetail)
def get_employee(
    employee_id: str,
    service: TalentRecommendationService = Depends(get_service)
) -> EmployeeDetail:
    """
    직원 상세 정보 조회 API

    - **employee_id**: 직원 ID (예: EMP_001)
    """
    try:
        employee = service.get_employee_detail(employee_id)
        if not employee:
            raise HTTPException(status_code=404, detail=f"직원을 찾을 수 없습니다: {employee_id}")
        return employee
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"직원 조회 중 오류 발생: {str(e)}")


@router.get("/departments", response_model=DepartmentListResponse)
def list_departments(
    service: TalentRecommendationService = Depends(get_service)
) -> DepartmentListResponse:
    """부서 목록 조회 API"""
    try:
        departments = service.get_departments()
        return DepartmentListResponse(departments=departments)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"부서 조회 중 오류 발생: {str(e)}")


@router.get("/skills", response_model=SkillListResponse)
def list_skills(
    service: TalentRecommendationService = Depends(get_service)
) -> SkillListResponse:
    """역량 목록 조회 API"""
    try:
        skills = service.get_skills()
        return SkillListResponse(skills=skills)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"역량 조회 중 오류 발생: {str(e)}")


@router.get("/stats", response_model=StatsResponse)
def get_stats(
    service: TalentRecommendationService = Depends(get_service)
) -> StatsResponse:
    """통계 정보 조회 API"""
    try:
        stats = service.get_stats()
        return StatsResponse(**stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"통계 조회 중 오류 발생: {str(e)}")
