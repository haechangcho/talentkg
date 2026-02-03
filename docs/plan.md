# TalentKG 서비스 구현 계획

시청 공무원 인재 추천 시스템 - Neo4j GraphRAG 기반

## 개요

가상의 시청 공무원 데이터를 생성하고, 정형+비정형 데이터를 Knowledge Graph로 통합하여 포지션 요구사항에 맞는 후보를 추천하는 시스템을 구축한다.

---

## 프로젝트 구조

```
talentkg/
├── docs/
│   ├── goal.md              # 프로젝트 목표
│   └── plan.md              # 구현 계획 (본 문서)
├── notebooks/
│   ├── 1_DataGenerator.ipynb    # 가상 공무원 데이터 생성
│   ├── 2_GraphBuilder.ipynb     # Neo4j 그래프 DB 구축
│   └── 3_TalentRetriever.ipynb  # GraphRAG 인재 추천
├── data/
│   └── employees.xlsx           # 생성된 공무원 데이터
├── .env.example
└── requirements.txt
```

---

## Phase 1: 데이터 생성 (1_DataGenerator.ipynb)

### 1.1 정형 데이터 생성

| 필드명 | 설명 | 예시 |
|--------|------|------|
| employee_id | 직원 고유 ID | EMP_001 |
| name | 이름 | 김철수 |
| department | 부서 | 도시계획과, 복지정책과 등 |
| position | 직급 | 9급, 7급, 5급 등 |
| job_series | 직렬 | 행정, 토목, 전산 등 |
| hire_date | 입사일 | 2015-03-01 |
| tenure_years | 근속연수 | 9 |
| performance_score | 평점 (1-5) | 4.2 |
| project_count | 프로젝트 참여 수 | 12 |
| training_hours | 교육 이수 시간 | 240 |
| award_count | 수상 횟수 | 3 |
| penalty_count | 징계 횟수 | 0 |
| skills | 보유 역량 | ["예산관리", "민원응대", "데이터분석"] |

### 1.2 비정형 데이터 생성

| 필드명 | 설명 | 생성 방식 |
|--------|------|-----------|
| supervisor_feedback | 상사 피드백 | LLM 생성 |
| peer_feedback | 동료 피드백 | LLM 생성 |
| performance_review | 성과 평가 서술 | LLM 생성 |
| complaint_response | 민원 대응 코멘트 | LLM 생성 |
| award_reason | 수상 사유 | LLM 생성 |
| penalty_reason | 징계 사유 (해당 시) | LLM 생성 |

### 1.3 생성 규모

- 총 100명의 가상 공무원 데이터 생성
- 10개 부서, 5개 직렬 분포
- 각 직원당 2-5개의 비정형 텍스트 생성

---

## Phase 2: 그래프 DB 구축 (2_GraphBuilder.ipynb)

### 2.1 노드 설계

```
[Employee]       - 직원 정보 (정형 데이터)
[Department]     - 부서
[Position]       - 직급
[JobSeries]      - 직렬
[Skill]          - 역량/스킬
[Project]        - 프로젝트
[Training]       - 교육
[Feedback]       - 피드백 청크 (비정형 → 임베딩)
[Award]          - 수상 기록
[Penalty]        - 징계 기록
```

### 2.2 관계(Relationship) 설계

```
(Employee)-[:WORKS_IN]->(Department)
(Employee)-[:HAS_POSITION]->(Position)
(Employee)-[:HAS_JOB_SERIES]->(JobSeries)
(Employee)-[:HAS_SKILL]->(Skill)
(Employee)-[:PARTICIPATED_IN]->(Project)
(Employee)-[:COMPLETED]->(Training)
(Employee)-[:HAS_FEEDBACK]->(Feedback)
(Employee)-[:RECEIVED]->(Award)
(Employee)-[:RECEIVED]->(Penalty)
(Department)-[:HAS_MEMBER]->(Employee)
(Project)-[:REQUIRES_SKILL]->(Skill)
```

### 2.3 그래프 스키마 다이어그램

```
                    ┌──────────┐
                    │Department│
                    └────┬─────┘
                         │WORKS_IN
    ┌────────┐     ┌─────┴─────┐     ┌────────┐
    │Position│◄────┤  Employee │────►│JobSeries│
    └────────┘     └─────┬─────┘     └────────┘
                         │
         ┌───────┬───────┼───────┬───────┐
         ▼       ▼       ▼       ▼       ▼
     ┌──────┐┌──────┐┌──────┐┌─────┐┌───────┐
     │Skill ││Project││Training│Award ││Penalty│
     └──────┘└──────┘└──────┘└─────┘└───────┘
                         │
                         ▼
                   ┌──────────┐
                   │ Feedback │  ← 벡터 임베딩
                   └──────────┘
```

### 2.4 벡터 인덱스 구축

- Feedback 노드에 OpenAI text-embedding-3-small 임베딩 적용
- 코사인 유사도 기반 벡터 인덱스 생성

---

## Phase 3: 인재 추천 시스템 (3_TalentRetriever.ipynb)

### 3.1 검색 방식 (ToolsRetriever 통합)

#### 3.1.1 Vector Retriever
- **용도**: 비정형 텍스트 기반 의미론적 유사도 검색
- **대상**: Feedback 노드 (피드백, 성과평가, 민원대응 등)
- **예시 쿼리**: "협업 능력이 뛰어난 직원"

#### 3.1.2 VectorCypher Retriever
- **용도**: 벡터 검색 + 그래프 탐색 복합 검색
- **활용**: 유사 피드백을 가진 직원의 부서, 프로젝트 정보 함께 반환
- **예시 쿼리**: "데이터 분석 역량이 있고 IT 관련 프로젝트 경험이 있는 직원"

#### 3.1.3 Text2Cypher Retriever
- **용도**: 자연어 → Cypher 쿼리 변환으로 구조적 검색
- **예시 쿼리**:
  - "7급 이상 행정직 중 프로젝트 5개 이상 참여한 직원"
  - "도시계획과에서 근속 5년 이상인 직원 목록"

### 3.2 하이브리드 점수 산정

```
최종점수 = α × 규칙기반점수 + β × 유사도점수

규칙기반점수:
- 직급 매칭: 20%
- 직렬 매칭: 20%
- 근속연수: 15%
- 성과 평점: 25%
- 교육 이수: 10%
- 수상/징계: 10%

유사도점수:
- Feedback 임베딩 코사인 유사도
- 그래프 기반 경로 유사도
```

### 3.3 추천 근거 제시

추천 결과에 다음 근거 정보 포함:

1. **매칭된 노드/관계**: 어떤 Skill, Project, Department가 매칭되었는지
2. **관련 피드백 스팬**: 추천에 기여한 피드백 텍스트 하이라이트
3. **그래프 경로**: 요구사항 → 추천 직원 간 연결 경로 시각화

### 3.4 RAG 프롬프트 템플릿

```python
prompt_template = """당신은 시청 인사 담당 전문가입니다.

포지션 요구사항: {query_text}

검색된 후보자 정보:
{context}

지침:
1. 요구사항에 가장 적합한 후보자를 추천하세요.
2. 각 후보자의 추천 점수와 근거를 제시하세요.
3. 근거는 구체적인 데이터(경력, 피드백, 프로젝트 등)를 인용하세요.

답변 형식:
### 추천 후보자
1. [이름] (부서/직급) - 추천점수: X점
   - 매칭 역량: [스킬 목록]
   - 주요 경력: [프로젝트/성과]
   - 추천 근거: [관련 피드백 인용]
"""
```

---

## Phase 4: 기술 스택

### 4.1 필수 패키지

```
# requirements.txt
neo4j-graphrag[openai]
neo4j
pandas
openpyxl
faker               # 가상 데이터 생성
openai              # LLM API (데이터 생성 + RAG)
python-dotenv
ipykernel
jupyter
```

### 4.2 환경 설정

```
# .env.example
NEO4J_URI=neo4j://localhost:7687
NEO4J_PASSWORD=your_password
OPENAI_API_KEY=your_api_key
```

---

## 구현 순서

| 단계 | 작업 | 산출물 |
|------|------|--------|
| 1 | 가상 공무원 정형 데이터 생성 | employees_structured.xlsx |
| 2 | LLM으로 비정형 텍스트 생성 | employees_full.xlsx |
| 3 | Neo4j 스키마 및 제약조건 생성 | Graph Schema |
| 4 | 노드 및 관계 데이터 적재 | Knowledge Graph |
| 5 | Feedback 임베딩 및 벡터 인덱스 | Vector Index |
| 6 | Vector Retriever 구현 | 의미 검색 기능 |
| 7 | VectorCypher Retriever 구현 | 복합 검색 기능 |
| 8 | Text2Cypher Retriever 구현 | 구조 검색 기능 |
| 9 | ToolsRetriever 통합 | 통합 검색 |
| 10 | 하이브리드 점수 산정 로직 | 추천 점수 |
| 11 | 추천 근거 생성 | 설명 가능한 추천 |
| 12 | GraphRAG 파이프라인 완성 | 최종 시스템 |

---

## 예상 쿼리 예시

```
1. "도시개발 프로젝트 PM 후보 추천해줘. 7급 이상, 토목직렬 우대"

2. "민원 대응 능력이 뛰어난 복지정책과 직원 추천"

3. "데이터 분석 역량이 있고 IT 프로젝트 경험이 있는 5급 후보"

4. "협업 능력과 리더십이 검증된 부서장 후보"
```

---

## 참고 자료

- [Neo4j GraphRAG 파이썬 패키지 위키독스](https://wikidocs.net/307512)
- graphrag-tools-retriever 프로젝트 (벤치마킹)
