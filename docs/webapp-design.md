# TalentKG Web Application 설계

3_TalentRetriever.ipynb의 GraphRAG 인재 추천 기능을 Web Application으로 제공

---

## 1. 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend                                 │
│                    (Streamlit / Gradio)                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐    │
│   │  검색 입력   │  │  필터 옵션   │  │   결과 표시 영역     │    │
│   │  (자연어)    │  │ (부서/직급)  │  │  (추천 목록/상세)    │    │
│   └─────────────┘  └─────────────┘  └─────────────────────┘    │
│                                                                  │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP API
┌────────────────────────────▼────────────────────────────────────┐
│                         Backend                                  │
│                     (FastAPI / Flask)                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌──────────────────────────────────────────────────────┐     │
│   │                   TalentRetriever                     │     │
│   │  ┌────────────┬────────────┬────────────────────┐   │     │
│   │  │  Vector    │ VectorCypher│   Text2Cypher     │   │     │
│   │  │ Retriever  │  Retriever  │    Retriever      │   │     │
│   │  └────────────┴────────────┴────────────────────┘   │     │
│   │                      │                               │     │
│   │              ToolsRetriever (통합)                   │     │
│   │                      │                               │     │
│   │                  GraphRAG                            │     │
│   └──────────────────────┼───────────────────────────────┘     │
│                          │                                      │
└──────────────────────────┼──────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
   ┌─────────┐      ┌───────────┐      ┌───────────┐
   │ Neo4j   │      │  OpenAI   │      │  OpenAI   │
   │ Graph DB│      │ Embedding │      │    LLM    │
   └─────────┘      └───────────┘      └───────────┘
```

---

## 2. 기술 스택

| 계층 | 기술 | 선택 이유 |
|------|------|-----------|
| Frontend | **Streamlit** | Python 기반, 빠른 프로토타이핑, 데이터 앱 특화 |
| Backend | **FastAPI** | 비동기 지원, OpenAPI 자동 문서화, 타입 힌트 |
| Database | **Neo4j** | 기존 Knowledge Graph 활용 |
| LLM | **OpenAI GPT-4o** | GraphRAG 추천 생성 |
| Embedding | **text-embedding-3-small** | 벡터 검색 |

---

## 3. 화면 설계

### 3.1 메인 페이지 (인재 추천)

```
┌─────────────────────────────────────────────────────────────────┐
│  🏛️ TalentKG - 시청 인재 추천 시스템                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 🔍 포지션 요구사항을 입력하세요                           │   │
│  │ ┌─────────────────────────────────────────────────────┐ │   │
│  │ │ 도시개발 프로젝트 PM 후보 추천. 7급 이상, 토목직렬    │ │   │
│  │ │ 우대, 프로젝트관리 역량 필수                          │ │   │
│  │ └─────────────────────────────────────────────────────┘ │   │
│  │                                        [🔍 추천 검색]    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌─ 필터 옵션 (선택) ─────────────────────────────────────────┐ │
│  │ 부서: [전체 ▼]  직급: [전체 ▼]  직렬: [전체 ▼]            │ │
│  │ 최소 근속연수: [0  ] 년   최소 성과점수: [0.0] 점          │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                  │
├─────────────────────────────────────────────────────────────────┤
│  📋 추천 결과                                                    │
│  ─────────────────────────────────────────────────────────────  │
│                                                                  │
│  ┌─ 1위: 김철수 (추천점수: 92점) ─────────────────────────────┐ │
│  │ 📍 도시계획과 / 6급 / 토목                                 │ │
│  │ 📅 근속 12년 | ⭐ 성과 4.3 | 🏆 수상 3회                   │ │
│  │ 🔧 역량: 프로젝트관리, CAD, GIS, 예산관리                  │ │
│  │ 📁 프로젝트: 도시재생 뉴딜사업, 스마트시티 구축            │ │
│  │ ────────────────────────────────────────────────────────── │ │
│  │ 💬 추천 근거:                                              │ │
│  │ "도시재생 뉴딜사업에서 PM으로 활약하며 우수한 성과를       │ │
│  │  달성했습니다. 상사 피드백에서 '프로젝트 일정 관리와       │ │
│  │  이해관계자 조율 능력이 탁월하다'는 평가를 받았습니다."    │ │
│  │                                            [상세보기 ▶]    │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                  │
│  ┌─ 2위: 박영희 (추천점수: 87점) ─────────────────────────────┐ │
│  │ ...                                                        │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 직원 상세 페이지

```
┌─────────────────────────────────────────────────────────────────┐
│  👤 김철수 (EMP_042) 상세 프로필                    [← 목록]    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─ 기본 정보 ──────────────────────────────────────────────┐  │
│  │ 부서: 도시계획과    직급: 6급    직렬: 토목              │  │
│  │ 입사일: 2012-03-01  근속: 12년   성과점수: 4.3/5.0       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ 보유 역량 ──────────────────────────────────────────────┐  │
│  │ [프로젝트관리] [CAD] [GIS] [예산관리] [협상]             │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ 참여 프로젝트 ──────────────────────────────────────────┐  │
│  │ • 도시재생 뉴딜사업 (2020-2022)                          │  │
│  │ • 스마트시티 구축 (2018-2020)                            │  │
│  │ • 주민센터 리모델링 (2016-2018)                          │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ 피드백 ─────────────────────────────────────────────────┐  │
│  │ 📝 상사 피드백:                                          │  │
│  │ "프로젝트 일정 관리와 이해관계자 조율 능력이 탁월합니다.  │  │
│  │  복잡한 도시개발 사업을 성공적으로 이끌어..."            │  │
│  │                                                           │  │
│  │ 📝 동료 피드백:                                          │  │
│  │ "협업 시 의견을 경청하고 합리적인 조율을 잘합니다..."    │  │
│  │                                                           │  │
│  │ 📝 성과 평가:                                            │  │
│  │ "도시재생 뉴딜사업에서 PM으로서 예산 절감과 일정 준수..." │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ 수상 이력 ──────────────────────────────────────────────┐  │
│  │ 🏆 전자정부 발전 유공자 행정안전부장관 표창 (2021)        │  │
│  │ 🏆 정책품질관리 우수사례 선정 (2019)                      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.3 직원 검색/탐색 페이지

```
┌─────────────────────────────────────────────────────────────────┐
│  🔎 직원 검색 및 탐색                                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─ 검색 조건 ──────────────────────────────────────────────┐  │
│  │ 부서: [도시계획과 ▼]  직급: [6급 이상 ▼]  직렬: [토목 ▼] │  │
│  │ 역량: [프로젝트관리] [+추가]                              │  │
│  │                                           [검색]  [초기화] │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ 검색 결과 (12명) ───────────────────────────────────────┐  │
│  │ ┌────────────────────────────────────────────────────┐   │  │
│  │ │ 김철수 | 도시계획과 | 6급 | 토목 | ⭐4.3 | 12년    │   │  │
│  │ └────────────────────────────────────────────────────┘   │  │
│  │ ┌────────────────────────────────────────────────────┐   │  │
│  │ │ 이영희 | 도시계획과 | 5급 | 토목 | ⭐4.5 | 18년    │   │  │
│  │ └────────────────────────────────────────────────────┘   │  │
│  │ ...                                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. API 설계

### 4.1 엔드포인트 목록

| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/recommend` | 자연어 기반 인재 추천 |
| GET | `/api/employees` | 직원 목록 조회 (필터링) |
| GET | `/api/employees/{id}` | 직원 상세 조회 |
| GET | `/api/departments` | 부서 목록 |
| GET | `/api/skills` | 역량 목록 |
| GET | `/api/stats` | 통계 정보 |

### 4.2 API 상세

#### POST /api/recommend
```json
// Request
{
  "query": "도시개발 프로젝트 PM 후보. 7급 이상, 토목직렬 우대",
  "filters": {
    "departments": ["도시계획과", "건설과"],
    "min_position": "7급",
    "job_series": ["토목"],
    "min_tenure": 5,
    "min_score": 3.5
  },
  "top_k": 5
}

// Response
{
  "query": "도시개발 프로젝트 PM 후보...",
  "recommendations": [
    {
      "rank": 1,
      "employee_id": "EMP_042",
      "name": "김철수",
      "department": "도시계획과",
      "position": "6급",
      "job_series": "토목",
      "score": 92,
      "matching_skills": ["프로젝트관리", "CAD", "GIS"],
      "matching_projects": ["도시재생 뉴딜사업"],
      "evidence": "도시재생 뉴딜사업에서 PM으로 활약하며...",
      "feedback_highlight": "프로젝트 일정 관리와 이해관계자 조율 능력이 탁월..."
    },
    // ...
  ],
  "summary": "총 5명의 후보를 추천합니다. 1위 김철수는...",
  "retriever_used": "vectorcypher_retriever"
}
```

#### GET /api/employees
```json
// Request: GET /api/employees?department=도시계획과&position=6급&skills=프로젝트관리

// Response
{
  "total": 12,
  "employees": [
    {
      "employee_id": "EMP_042",
      "name": "김철수",
      "department": "도시계획과",
      "position": "6급",
      "job_series": "토목",
      "tenure_years": 12,
      "performance_score": 4.3,
      "skills": ["프로젝트관리", "CAD", "GIS", "예산관리"]
    },
    // ...
  ]
}
```

#### GET /api/employees/{id}
```json
// Response
{
  "employee_id": "EMP_042",
  "name": "김철수",
  "department": "도시계획과",
  "position": "6급",
  "job_series": "토목",
  "hire_date": "2012-03-01",
  "tenure_years": 12,
  "performance_score": 4.3,
  "skills": ["프로젝트관리", "CAD", "GIS", "예산관리", "협상"],
  "projects": ["도시재생 뉴딜사업", "스마트시티 구축", "주민센터 리모델링"],
  "trainings": ["리더십과정", "프로젝트관리과정", "협상스킬과정"],
  "feedbacks": {
    "supervisor": "프로젝트 일정 관리와 이해관계자 조율 능력이 탁월합니다...",
    "peer": "협업 시 의견을 경청하고 합리적인 조율을 잘합니다...",
    "performance": "도시재생 뉴딜사업에서 PM으로서 예산 절감과 일정 준수..."
  },
  "awards": [
    {"reason": "전자정부 발전 유공자 행정안전부장관 표창", "year": 2021},
    {"reason": "정책품질관리 우수사례 선정", "year": 2019}
  ],
  "penalties": []
}
```

---

## 5. 프로젝트 구조

```
talentkg/
├── webapp/
│   ├── app.py                 # Streamlit 메인 앱
│   ├── pages/
│   │   ├── 1_recommend.py     # 인재 추천 페이지
│   │   ├── 2_search.py        # 직원 검색 페이지
│   │   └── 3_detail.py        # 직원 상세 페이지
│   ├── api/
│   │   ├── main.py            # FastAPI 앱
│   │   ├── routes/
│   │   │   ├── recommend.py   # 추천 API
│   │   │   └── employees.py   # 직원 API
│   │   └── services/
│   │       └── retriever.py   # TalentRetriever 래퍼
│   ├── components/
│   │   ├── search_box.py      # 검색 입력 컴포넌트
│   │   ├── filter_panel.py    # 필터 패널 컴포넌트
│   │   ├── result_card.py     # 결과 카드 컴포넌트
│   │   └── employee_detail.py # 상세 정보 컴포넌트
│   └── utils/
│       ├── neo4j_client.py    # Neo4j 연결
│       └── config.py          # 설정 관리
├── notebooks/
│   └── ...
└── docs/
    └── webapp-design.md       # 본 문서
```

---

## 6. 핵심 서비스 클래스 설계

```python
# webapp/api/services/retriever.py

class TalentRecommendationService:
    """인재 추천 서비스"""

    def __init__(self):
        self.driver = neo4j.GraphDatabase.driver(...)
        self.llm = OpenAILLM(model_name="gpt-4o")
        self.embedder = OpenAIEmbeddings(model="text-embedding-3-small")
        self.tools_retriever = self._init_tools_retriever()
        self.graphrag = self._init_graphrag()

    def recommend(
        self,
        query: str,
        filters: Optional[FilterOptions] = None,
        top_k: int = 5
    ) -> RecommendationResult:
        """
        자연어 쿼리 기반 인재 추천

        Args:
            query: 포지션 요구사항 (자연어)
            filters: 필터 옵션 (부서, 직급, 직렬 등)
            top_k: 추천 인원 수

        Returns:
            추천 결과 (순위, 점수, 근거 포함)
        """
        pass

    def search_employees(
        self,
        filters: FilterOptions
    ) -> List[EmployeeSummary]:
        """구조적 조건 기반 직원 검색"""
        pass

    def get_employee_detail(
        self,
        employee_id: str
    ) -> EmployeeDetail:
        """직원 상세 정보 조회"""
        pass

    def _calculate_hybrid_score(
        self,
        employee: dict,
        requirements: dict,
        similarity_score: float
    ) -> float:
        """하이브리드 점수 계산"""
        pass
```

---

## 7. 데이터 모델

```python
# Pydantic 모델

class FilterOptions(BaseModel):
    departments: Optional[List[str]] = None
    min_position: Optional[str] = None  # "7급", "6급" 등
    job_series: Optional[List[str]] = None
    min_tenure: Optional[int] = None
    min_score: Optional[float] = None
    required_skills: Optional[List[str]] = None

class RecommendationRequest(BaseModel):
    query: str
    filters: Optional[FilterOptions] = None
    top_k: int = 5

class RecommendedEmployee(BaseModel):
    rank: int
    employee_id: str
    name: str
    department: str
    position: str
    job_series: str
    score: float
    matching_skills: List[str]
    matching_projects: List[str]
    evidence: str
    feedback_highlight: Optional[str]

class RecommendationResponse(BaseModel):
    query: str
    recommendations: List[RecommendedEmployee]
    summary: str
    retriever_used: str

class EmployeeDetail(BaseModel):
    employee_id: str
    name: str
    department: str
    position: str
    job_series: str
    hire_date: str
    tenure_years: int
    performance_score: float
    skills: List[str]
    projects: List[str]
    trainings: List[str]
    feedbacks: dict
    awards: List[dict]
    penalties: List[dict]
```

---

## 8. 실행 방법 (예정)

```bash
# 1. API 서버 실행
cd webapp/api
uvicorn main:app --reload --port 8000

# 2. Streamlit 앱 실행
cd webapp
streamlit run app.py --server.port 8501

# 또는 Docker Compose로 통합 실행
docker-compose -f docker-compose.webapp.yml up
```

---

## 9. 향후 확장 고려사항

1. **인증/권한**: 관리자/일반 사용자 권한 분리
2. **이력 관리**: 추천 이력 저장 및 조회
3. **피드백 수집**: 추천 결과에 대한 사용자 피드백
4. **대시보드**: 부서별/직급별 인재 현황 시각화
5. **알림**: 적합 인재 발생 시 알림 기능
6. **비교 기능**: 복수 후보자 비교 화면
