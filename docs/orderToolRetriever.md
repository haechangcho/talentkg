ToolsRetriever 실행 순서

1. 사용자 쿼리 분석 (LLM)
   "협업 능력과 리더십이 검증된 부서장 후보. 근속 10년 이상 우대"
                    ↓
2. LLM이 Tool 선택 결정
   - "협업 능력과 리더십" → vector_retriever (피드백 의미 검색)
   - "근속 10년 이상" → text2cypher_retriever (구조적 조건 검색)
                    ↓
3. 선택된 Retriever들 실행
   ┌─────────────────────┐  ┌─────────────────────────┐
   │ vector_retriever    │  │ text2cypher_retriever   │
   │ - 피드백 임베딩 검색 │  │ - Cypher 쿼리 생성       │
   │ - 결과: 5개         │  │ - "근속 >= 10" 조건 실행  │
   └─────────────────────┘  │ - 결과: 27개             │
                            └─────────────────────────┘
                    ↓
4. 결과 병합 (총 32개)
   - 각 item에 metadata.tool로 출처 표시
   - 순서는 호출된 순서대로 누적
                    ↓
5. Context로 LLM에 전달 → 최종 추천 생성
실제 생성된 Cypher 예시
text2cypher_retriever가 생성한 쿼리:


MATCH (e:Employee)-[:WORKS_IN]->(d:Department)
MATCH (e)-[:HAS_POSITION]->(p:Position)
WHERE e.tenure_years >= 10
RETURN e.employee_id, e.name, d.name AS department, 
       p.name AS position, e.tenure_years, e.performance_score
ORDER BY e.performance_score DESC
결과 병합 방식
순서	출처	결과 예시
1~5	vector_retriever	피드백 내용 (협업, 리더십 관련)
6~32	text2cypher_retriever	구조적 데이터 (근속 10년 이상 직원)
LLM은 두 결과를 종합해서 안예지(피드백에서 리더십 언급 + 근속 15년)를 1위로 추천합니다.