from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from neo4j_graphrag.llm import OpenAILLM
from neo4j_graphrag.retrievers import VectorRetriever, VectorCypherRetriever, Text2CypherRetriever, ToolsRetriever
from neo4j_graphrag.embeddings.openai import OpenAIEmbeddings
from neo4j_graphrag.generation import RagTemplate, GraphRAG

from ...utils import config, get_driver


class FilterOptions(BaseModel):
    departments: Optional[List[str]] = None
    min_position: Optional[str] = None
    job_series: Optional[List[str]] = None
    min_tenure: Optional[int] = None
    min_score: Optional[float] = None
    required_skills: Optional[List[str]] = None


class RecommendedEmployee(BaseModel):
    rank: int
    employee_id: str
    name: str
    department: str
    position: str
    job_series: str
    tenure_years: int
    performance_score: float
    score: float
    skills: List[str]
    projects: List[str]
    evidence: str


class RecommendationResponse(BaseModel):
    query: str
    recommendations: List[RecommendedEmployee]
    summary: str


class EmployeeSummary(BaseModel):
    employee_id: str
    name: str
    department: str
    position: str
    job_series: str
    tenure_years: int
    performance_score: float
    skills: List[str]


class EmployeeDetail(BaseModel):
    employee_id: str
    name: str
    department: str
    position: str
    job_series: str
    hire_date: str
    tenure_years: int
    performance_score: float
    project_count: int
    training_hours: int
    award_count: int
    penalty_count: int
    skills: List[str]
    projects: List[str]
    trainings: List[str]
    feedbacks: Dict[str, str]
    awards: List[str]
    penalties: List[str]


class TalentRecommendationService:
    """인재 추천 서비스"""

    def __init__(self):
        print("Initializing TalentRecommendationService...")
        self.driver = get_driver()
        print(f"Neo4j driver connected: {config.NEO4J_URI}")

        self.llm = OpenAILLM(
            model_name=config.LLM_MODEL,
            model_params={"temperature": 0}
        )
        print(f"LLM initialized: {config.LLM_MODEL}")

        self.embedder = OpenAIEmbeddings(model=config.EMBEDDING_MODEL)
        print(f"Embedder initialized: {config.EMBEDDING_MODEL}")

        self._init_retrievers()
        print("Service initialization complete.")

    def _init_retrievers(self):
        """Retriever 초기화"""
        # Vector Retriever
        self.vector_retriever = VectorRetriever(
            driver=self.driver,
            index_name=config.VECTOR_INDEX_NAME,
            embedder=self.embedder
        )

        # VectorCypher Retriever
        retrieval_query = """
        WITH node AS feedback, score
        MATCH (e:Employee)-[:HAS_FEEDBACK]->(feedback)
        OPTIONAL MATCH (e)-[:WORKS_IN]->(d:Department)
        OPTIONAL MATCH (e)-[:HAS_POSITION]->(p:Position)
        OPTIONAL MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        OPTIONAL MATCH (e)-[:PARTICIPATED_IN]->(pr:Project)

        RETURN
            e.employee_id AS employee_id,
            e.name AS name,
            coalesce(d.name, 'Unknown') AS department,
            coalesce(p.name, 'Unknown') AS position,
            coalesce(j.name, 'Unknown') AS job_series,
            coalesce(e.tenure_years, 0) AS tenure_years,
            coalesce(e.performance_score, 0.0) AS performance_score,
            feedback.content AS feedback_content,
            feedback.type AS feedback_type,
            score AS similarity_score,
            collect(DISTINCT s.name) AS skills,
            collect(DISTINCT pr.name) AS projects
        """

        self.vector_cypher_retriever = VectorCypherRetriever(
            driver=self.driver,
            index_name=config.VECTOR_INDEX_NAME,
            retrieval_query=retrieval_query,
            embedder=self.embedder
        )

        # Text2Cypher Retriever
        neo4j_schema = self._get_schema()
        examples = self._get_cypher_examples()

        self.text2cypher_retriever = Text2CypherRetriever(
            driver=self.driver,
            llm=self.llm,
            neo4j_schema=neo4j_schema,
            examples=examples
        )

        # Tools Retriever
        vector_tool = self.vector_retriever.convert_to_tool(
            name="vector_retriever",
            description="피드백 텍스트 기반 의미론적 검색. 직원의 역량, 성격, 협업능력 등 비정형적 특성을 찾을 때 사용합니다."
        )
        vector_cypher_tool = self.vector_cypher_retriever.convert_to_tool(
            name="vectorcypher_retriever",
            description="피드백 기반 검색 + 직원의 상세 정보를 함께 반환. 특정 역량을 가진 직원의 전체 프로필을 찾을 때 사용합니다."
        )
        text2cypher_tool = self.text2cypher_retriever.convert_to_tool(
            name="text2cypher_retriever",
            description="구조적 조건 기반 검색. 직급, 부서, 근속연수, 성과점수 등 정확한 조건으로 검색할 때 사용합니다."
        )

        self.tools_retriever = ToolsRetriever(
            driver=self.driver,
            llm=self.llm,
            tools=[vector_tool, vector_cypher_tool, text2cypher_tool]
        )

        # GraphRAG
        prompt_template = RagTemplate(
            template="""당신은 시청 인사 담당 전문가입니다.

포지션 요구사항: {query_text}

검색된 후보자 정보:
{context}

중요 지침:
1. 요구사항에 적합한 후보자를 최대 5명까지 추천하세요.
2. [필터조건]이 명시된 경우, 해당 조건을 반드시 충족하는 후보자만 추천하세요.
   - "직급: X급 이상"이면 X급, (X-1)급... 만 추천 (예: 7급 이상 = 7급, 6급, 5급, 4급)
   - "직렬: X"이면 해당 직렬만 추천
   - "부서: X"이면 해당 부서만 추천
3. 각 후보자마다 반드시 employee_id(예: EMP_001)를 명시하세요.
4. 각 후보자의 추천 점수(100점 만점)와 근거를 제시하세요.
5. 근거는 구체적인 데이터(경력, 피드백, 프로젝트 등)를 인용하세요.
6. 필터 조건에 맞는 후보자가 없으면 "조건에 맞는 후보자가 없습니다"라고 답변하세요.

출력 형식:
1위: [이름](EMP_XXX) - XX점
- 근거: ...

2위: [이름](EMP_XXX) - XX점
- 근거: ...

답변:""",
            expected_inputs=["context", "query_text"]
        )

        self.graphrag = GraphRAG(
            llm=self.llm,
            retriever=self.tools_retriever,
            prompt_template=prompt_template
        )

    def _get_schema(self) -> str:
        """Neo4j 스키마 정보"""
        with self.driver.session() as session:
            node_info = session.run("""
                CALL db.schema.nodeTypeProperties()
                YIELD nodeType, propertyName
                RETURN nodeType, collect(propertyName) as properties
            """).data()

            patterns = session.run("""
                MATCH (n)-[r]->(m)
                RETURN DISTINCT labels(n)[0] as source, type(r) as relationship, labels(m)[0] as target
                LIMIT 20
            """).data()

            schema_text = "=== Neo4j Schema ===\n노드 타입:\n"
            for node in node_info:
                schema_text += f"- {node['nodeType']}: {node['properties']}\n"

            schema_text += "\n관계 패턴:\n"
            for pattern in patterns:
                schema_text += f"- ({pattern['source']})-[:{pattern['relationship']}]->({pattern['target']})\n"

            return schema_text

    def _get_cypher_examples(self) -> List[str]:
        """Text2Cypher 예시"""
        return [
            """
            USER INPUT: 7급 이상 행정직 중 프로젝트 5개 이상 참여한 직원
            CYPHER QUERY:
            MATCH (e:Employee)-[:HAS_POSITION]->(p:Position)
            MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries {name: "행정"})
            WHERE p.name IN ["7급", "6급", "5급", "4급"] AND e.project_count >= 5
            MATCH (e)-[:WORKS_IN]->(d:Department)
            RETURN e.employee_id, e.name, p.name AS position, d.name AS department, e.performance_score
            ORDER BY e.performance_score DESC
            """,
            """
            USER INPUT: 복지정책과 5급 이상 직원
            CYPHER QUERY:
            MATCH (e:Employee)-[:WORKS_IN]->(d:Department {name: "복지정책과"})
            MATCH (e)-[:HAS_POSITION]->(p:Position)
            WHERE p.name IN ["5급", "4급"]
            RETURN e.employee_id, e.name, p.name AS position, e.performance_score
            ORDER BY e.performance_score DESC
            """,
            """
            USER INPUT: 데이터분석 역량을 가진 전산직 직원
            CYPHER QUERY:
            MATCH (e:Employee)-[:HAS_JOB_SERIES]->(j:JobSeries {name: "전산"})
            MATCH (e)-[:HAS_SKILL]->(s:Skill {name: "데이터분석"})
            MATCH (e)-[:WORKS_IN]->(d:Department)
            MATCH (e)-[:HAS_POSITION]->(p:Position)
            RETURN e.employee_id, e.name, d.name AS department, p.name AS position, e.performance_score
            ORDER BY e.performance_score DESC
            """
        ]

    def recommend(self, query: str, filters: Optional[FilterOptions] = None, top_k: int = 5) -> RecommendationResponse:
        """자연어 쿼리 기반 인재 추천"""
        import re

        # 필터 조건을 쿼리에 추가
        enhanced_query = query
        if filters:
            filter_parts = []
            if filters.departments:
                filter_parts.append(f"부서: {', '.join(filters.departments)}")
            if filters.min_position:
                filter_parts.append(f"직급: {filters.min_position} 이상")
            if filters.job_series:
                filter_parts.append(f"직렬: {', '.join(filters.job_series)}")
            if filters.min_tenure:
                filter_parts.append(f"근속연수: {filters.min_tenure}년 이상")
            if filters.min_score:
                filter_parts.append(f"성과점수: {filters.min_score}점 이상")
            if filters.required_skills:
                filter_parts.append(f"필요역량: {', '.join(filters.required_skills)}")
            if filter_parts:
                enhanced_query = f"{query} [필터조건: {', '.join(filter_parts)}]"

        print(f"Enhanced query: {enhanced_query}")

        try:
            result = self.graphrag.search(query_text=enhanced_query, return_context=True)
        except Exception as e:
            print(f"GraphRAG search error: {e}")
            return RecommendationResponse(
                query=query,
                recommendations=[],
                summary=f"검색 중 오류가 발생했습니다: {str(e)}"
            )

        # 1. LLM 응답에서 employee_id 추출
        answer = result.answer
        employee_ids_from_answer = re.findall(r'EMP_\d+', answer)
        llm_employee_ids = list(dict.fromkeys(employee_ids_from_answer))
        print(f"Employee IDs from LLM answer: {llm_employee_ids}")

        # 2. Retriever 결과에서도 employee_id 추출 (보완용)
        retriever_employee_ids = []
        if hasattr(result, 'retriever_result') and result.retriever_result:
            items = getattr(result.retriever_result, 'items', [])
            for item in items:
                content_str = str(item.content) if hasattr(item, 'content') else str(item)
                found_ids = re.findall(r'EMP_\d+', content_str)
                for emp_id in found_ids:
                    if emp_id not in retriever_employee_ids:
                        retriever_employee_ids.append(emp_id)
        print(f"Employee IDs from retriever: {retriever_employee_ids}")

        # 3. 모든 후보 ID 합치기 (LLM 우선, 중복 제거)
        all_candidate_ids = llm_employee_ids.copy()
        for emp_id in retriever_employee_ids:
            if emp_id not in all_candidate_ids:
                all_candidate_ids.append(emp_id)

        # Neo4j에서 직원 정보 조회 (필터 적용)
        recommendations = []
        employees_data = {}
        filtered_ids = []

        if all_candidate_ids:
            employees_data = self._get_employees_by_ids_with_filter(all_candidate_ids, filters)
            # 필터된 직원만 추천 목록에 추가 (LLM 언급 순서 우선)
            filtered_ids = [eid for eid in all_candidate_ids if eid in employees_data][:top_k]
            print(f"Filtered employee IDs: {filtered_ids}")

        # 4. 결과가 top_k보다 부족하면 Neo4j에서 필터 조건으로 직접 검색
        if len(filtered_ids) < top_k:
            additional_employees = self._search_employees_by_filter(filters, top_k * 2)
            for emp in additional_employees:
                emp_id = emp['employee_id']
                if emp_id not in filtered_ids and len(filtered_ids) < top_k:
                    filtered_ids.append(emp_id)
                    employees_data[emp_id] = emp
            print(f"Final employee IDs after Neo4j supplement: {filtered_ids}")

        # 추천 목록 생성
        for rank, emp_id in enumerate(filtered_ids, 1):
            emp = employees_data[emp_id]
            # LLM 응답에서 해당 직원의 점수 추출 시도
            score_match = re.search(rf'{emp_id}[^\d]*(\d+)\s*점', answer)
            if not score_match:
                # 이름으로도 점수 찾기 시도
                name = emp.get('name', '')
                if name:
                    score_match = re.search(rf'{name}[^\d]*(\d+)\s*점', answer)
            score = int(score_match.group(1)) if score_match else (100 - rank * 5)

            recommendations.append(RecommendedEmployee(
                rank=rank,
                employee_id=emp_id,
                name=emp.get('name', 'Unknown'),
                department=emp.get('department', 'Unknown'),
                position=emp.get('position', 'Unknown'),
                job_series=emp.get('job_series', 'Unknown'),
                tenure_years=emp.get('tenure_years', 0),
                performance_score=emp.get('performance_score', 0.0),
                score=float(score),
                skills=emp.get('skills', [])[:5],
                projects=emp.get('projects', [])[:3],
                evidence=emp.get('feedback_content', '')[:200] if emp.get('feedback_content') else ''
            ))

        # 최종 요약 생성 (실제 추천 결과 반영)
        final_summary_parts = []

        # 필터 정보 추가
        if filters:
            filter_info = []
            if filters.departments:
                filter_info.append(f"부서: {', '.join(filters.departments)}")
            if filters.min_position:
                filter_info.append(f"직급: {filters.min_position} 이상")
            if filters.job_series:
                filter_info.append(f"직렬: {', '.join(filters.job_series)}")
            if filters.min_tenure:
                filter_info.append(f"근속: {filters.min_tenure}년 이상")
            if filters.min_score:
                filter_info.append(f"성과: {filters.min_score}점 이상")
            if filter_info:
                final_summary_parts.append(f"[적용된 필터: {', '.join(filter_info)}]")

        # 실제 추천 결과 요약 생성
        if recommendations:
            rec_summary = f"총 **{len(recommendations)}명**의 후보자를 추천합니다.\n"
            for rec in recommendations:
                rec_summary += f"\n**{rec.rank}위: {rec.name}** ({rec.employee_id}) - {rec.score:.0f}점\n"
                rec_summary += f"- {rec.department} / {rec.position} / {rec.job_series}\n"
                rec_summary += f"- 근속 {rec.tenure_years}년, 성과 {rec.performance_score}\n"
                if rec.skills:
                    rec_summary += f"- 주요 역량: {', '.join(rec.skills[:3])}\n"
            final_summary_parts.append(rec_summary)
        else:
            final_summary_parts.append("조건에 맞는 후보자가 없습니다.")

        final_summary = "\n\n".join(final_summary_parts)

        return RecommendationResponse(
            query=query,
            recommendations=recommendations,
            summary=final_summary
        )

    def _get_employees_by_ids(self, employee_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """직원 ID 목록으로 상세 정보 조회"""
        query = """
        MATCH (e:Employee)
        WHERE e.employee_id IN $employee_ids
        OPTIONAL MATCH (e)-[:WORKS_IN]->(d:Department)
        OPTIONAL MATCH (e)-[:HAS_POSITION]->(p:Position)
        OPTIONAL MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        OPTIONAL MATCH (e)-[:PARTICIPATED_IN]->(pr:Project)
        OPTIONAL MATCH (e)-[:HAS_FEEDBACK]->(f:Feedback)

        RETURN
            e.employee_id AS employee_id,
            e.name AS name,
            coalesce(d.name, 'Unknown') AS department,
            coalesce(p.name, 'Unknown') AS position,
            coalesce(j.name, 'Unknown') AS job_series,
            coalesce(e.tenure_years, 0) AS tenure_years,
            coalesce(e.performance_score, 0.0) AS performance_score,
            collect(DISTINCT s.name) AS skills,
            collect(DISTINCT pr.name) AS projects,
            collect(DISTINCT f.content)[0] AS feedback_content
        """

        result = {}
        with self.driver.session() as session:
            records = session.run(query, employee_ids=employee_ids)
            for record in records:
                emp_id = record['employee_id']
                result[emp_id] = {
                    'name': record['name'],
                    'department': record['department'],
                    'position': record['position'],
                    'job_series': record['job_series'],
                    'tenure_years': record['tenure_years'] or 0,
                    'performance_score': record['performance_score'] or 0.0,
                    'skills': [s for s in record['skills'] if s],
                    'projects': [p for p in record['projects'] if p],
                    'feedback_content': record['feedback_content'] or ''
                }
        return result

    def _get_employees_by_ids_with_filter(
        self,
        employee_ids: List[str],
        filters: Optional[FilterOptions] = None
    ) -> Dict[str, Dict[str, Any]]:
        """직원 ID 목록으로 상세 정보 조회 (필터 적용)"""
        params = {"employee_ids": employee_ids}

        # 필터가 있으면 MATCH로 필터링, 없으면 OPTIONAL MATCH
        has_filters = filters and (filters.departments or filters.min_position or filters.job_series or filters.min_tenure or filters.min_score)

        if has_filters:
            # 기본 조건
            where_clauses = ["e.employee_id IN $employee_ids"]

            # Employee 노드 기본 조건
            if filters.min_tenure:
                where_clauses.append("e.tenure_years >= $min_tenure")
                params['min_tenure'] = filters.min_tenure
            if filters.min_score:
                where_clauses.append("e.performance_score >= $min_score")
                params['min_score'] = filters.min_score

            # 쿼리 시작
            query = "MATCH (e:Employee)\n"
            query += "WHERE " + " AND ".join(where_clauses) + "\n"

            # 부서 필터
            if filters.departments:
                query += "MATCH (e)-[:WORKS_IN]->(d:Department)\n"
                query += "WHERE d.name IN $departments\n"
                params['departments'] = filters.departments
            else:
                query += "OPTIONAL MATCH (e)-[:WORKS_IN]->(d:Department)\n"

            # 직급 필터
            if filters.min_position:
                position_order = {"9급": 1, "8급": 2, "7급": 3, "6급": 4, "5급": 5, "4급": 6}
                min_order = position_order.get(filters.min_position, 1)
                valid_positions = [p for p, o in position_order.items() if o >= min_order]
                query += "MATCH (e)-[:HAS_POSITION]->(p:Position)\n"
                query += "WHERE p.name IN $valid_positions\n"
                params['valid_positions'] = valid_positions
            else:
                query += "OPTIONAL MATCH (e)-[:HAS_POSITION]->(p:Position)\n"

            # 직렬 필터
            if filters.job_series:
                query += "MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)\n"
                query += "WHERE j.name IN $job_series\n"
                params['job_series'] = filters.job_series
            else:
                query += "OPTIONAL MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)\n"
        else:
            # 필터 없음 - 기존 방식
            query = """
            MATCH (e:Employee)
            WHERE e.employee_id IN $employee_ids
            OPTIONAL MATCH (e)-[:WORKS_IN]->(d:Department)
            OPTIONAL MATCH (e)-[:HAS_POSITION]->(p:Position)
            OPTIONAL MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)
            """

        # 나머지 관계 및 반환
        query += """
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        OPTIONAL MATCH (e)-[:PARTICIPATED_IN]->(pr:Project)
        OPTIONAL MATCH (e)-[:HAS_FEEDBACK]->(f:Feedback)
        RETURN
            e.employee_id AS employee_id,
            e.name AS name,
            coalesce(d.name, 'Unknown') AS department,
            coalesce(p.name, 'Unknown') AS position,
            coalesce(j.name, 'Unknown') AS job_series,
            coalesce(e.tenure_years, 0) AS tenure_years,
            coalesce(e.performance_score, 0.0) AS performance_score,
            collect(DISTINCT s.name) AS skills,
            collect(DISTINCT pr.name) AS projects,
            collect(DISTINCT f.content)[0] AS feedback_content
        """

        print(f"Filter query: {query}")
        print(f"Filter params: {params}")

        result = {}
        with self.driver.session() as session:
            records = session.run(query, params)
            for record in records:
                emp_id = record['employee_id']
                result[emp_id] = {
                    'name': record['name'],
                    'department': record['department'],
                    'position': record['position'],
                    'job_series': record['job_series'],
                    'tenure_years': record['tenure_years'] or 0,
                    'performance_score': record['performance_score'] or 0.0,
                    'skills': [s for s in record['skills'] if s],
                    'projects': [p for p in record['projects'] if p],
                    'feedback_content': record['feedback_content'] or ''
                }
        return result

    def _search_employees_by_filter(
        self,
        filters: Optional[FilterOptions],
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """필터 조건으로 직원 직접 검색 (추천 결과 보완용)"""
        query_parts = [
            "MATCH (e:Employee)-[:WORKS_IN]->(d:Department)",
            "MATCH (e)-[:HAS_POSITION]->(p:Position)",
            "MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)"
        ]
        where_clauses = []
        params = {"limit": limit}

        if filters:
            if filters.departments:
                where_clauses.append("d.name IN $departments")
                params['departments'] = filters.departments

            if filters.min_position:
                position_order = {"9급": 1, "8급": 2, "7급": 3, "6급": 4, "5급": 5, "4급": 6}
                min_order = position_order.get(filters.min_position, 1)
                valid_positions = [p for p, o in position_order.items() if o >= min_order]
                where_clauses.append("p.name IN $valid_positions")
                params['valid_positions'] = valid_positions

            if filters.job_series:
                where_clauses.append("j.name IN $job_series")
                params['job_series'] = filters.job_series

            if filters.min_tenure:
                where_clauses.append("e.tenure_years >= $min_tenure")
                params['min_tenure'] = filters.min_tenure

            if filters.min_score:
                where_clauses.append("e.performance_score >= $min_score")
                params['min_score'] = filters.min_score

        query = "\n".join(query_parts)
        if where_clauses:
            query += "\nWHERE " + " AND ".join(where_clauses)

        query += """
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        OPTIONAL MATCH (e)-[:PARTICIPATED_IN]->(pr:Project)
        OPTIONAL MATCH (e)-[:HAS_FEEDBACK]->(f:Feedback)
        WITH e, d, p, j,
             collect(DISTINCT s.name) AS skills,
             collect(DISTINCT pr.name) AS projects,
             collect(DISTINCT f.content)[0] AS feedback_content
        RETURN e.employee_id AS employee_id, e.name AS name,
               d.name AS department, p.name AS position, j.name AS job_series,
               e.tenure_years AS tenure_years, e.performance_score AS performance_score,
               skills, projects, feedback_content
        ORDER BY e.performance_score DESC
        LIMIT $limit
        """

        print(f"Neo4j direct search query: {query}")
        print(f"Neo4j direct search params: {params}")

        results = []
        with self.driver.session() as session:
            records = session.run(query, params)
            for record in records:
                results.append({
                    'employee_id': record['employee_id'],
                    'name': record['name'],
                    'department': record['department'],
                    'position': record['position'],
                    'job_series': record['job_series'],
                    'tenure_years': record['tenure_years'] or 0,
                    'performance_score': record['performance_score'] or 0.0,
                    'skills': [s for s in record['skills'] if s],
                    'projects': [p for p in record['projects'] if p],
                    'feedback_content': record['feedback_content'] or ''
                })
        return results

    def search_employees(self, filters: FilterOptions) -> List[EmployeeSummary]:
        """구조적 조건 기반 직원 검색"""
        query_parts = [
            "MATCH (e:Employee)-[:WORKS_IN]->(d:Department)",
            "MATCH (e)-[:HAS_POSITION]->(p:Position)",
            "MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)",
            "OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)"
        ]
        where_clauses = []
        params = {}

        if filters.departments:
            where_clauses.append("d.name IN $departments")
            params['departments'] = filters.departments

        if filters.min_position:
            position_order = {"9급": 1, "8급": 2, "7급": 3, "6급": 4, "5급": 5, "4급": 6}
            min_order = position_order.get(filters.min_position, 1)
            valid_positions = [p for p, o in position_order.items() if o >= min_order]
            where_clauses.append("p.name IN $valid_positions")
            params['valid_positions'] = valid_positions

        if filters.job_series:
            where_clauses.append("j.name IN $job_series")
            params['job_series'] = filters.job_series

        if filters.min_tenure:
            where_clauses.append("e.tenure_years >= $min_tenure")
            params['min_tenure'] = filters.min_tenure

        if filters.min_score:
            where_clauses.append("e.performance_score >= $min_score")
            params['min_score'] = filters.min_score

        query = "\n".join(query_parts)
        if where_clauses:
            query += "\nWHERE " + " AND ".join(where_clauses)

        query += """
        WITH e, d, p, j, collect(DISTINCT s.name) AS skills
        RETURN e.employee_id AS employee_id, e.name AS name,
               d.name AS department, p.name AS position, j.name AS job_series,
               e.tenure_years AS tenure_years, e.performance_score AS performance_score,
               skills
        ORDER BY e.performance_score DESC
        LIMIT 50
        """

        with self.driver.session() as session:
            result = session.run(query, params)
            employees = []
            for record in result:
                employees.append(EmployeeSummary(
                    employee_id=record['employee_id'],
                    name=record['name'],
                    department=record['department'],
                    position=record['position'],
                    job_series=record['job_series'],
                    tenure_years=record['tenure_years'] or 0,
                    performance_score=record['performance_score'] or 0,
                    skills=record['skills'] or []
                ))
            return employees

    def get_employee_detail(self, employee_id: str) -> Optional[EmployeeDetail]:
        """직원 상세 정보 조회"""
        query = """
        MATCH (e:Employee {employee_id: $employee_id})
        MATCH (e)-[:WORKS_IN]->(d:Department)
        MATCH (e)-[:HAS_POSITION]->(p:Position)
        MATCH (e)-[:HAS_JOB_SERIES]->(j:JobSeries)
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        OPTIONAL MATCH (e)-[:PARTICIPATED_IN]->(pr:Project)
        OPTIONAL MATCH (e)-[:COMPLETED]->(t:Training)
        OPTIONAL MATCH (e)-[:HAS_FEEDBACK]->(f:Feedback)
        OPTIONAL MATCH (e)-[:RECEIVED_AWARD]->(a:Award)
        OPTIONAL MATCH (e)-[:RECEIVED_PENALTY]->(pe:Penalty)

        RETURN e.employee_id AS employee_id, e.name AS name,
               d.name AS department, p.name AS position, j.name AS job_series,
               e.hire_date AS hire_date, e.tenure_years AS tenure_years,
               e.performance_score AS performance_score,
               e.project_count AS project_count, e.training_hours AS training_hours,
               e.award_count AS award_count, e.penalty_count AS penalty_count,
               collect(DISTINCT s.name) AS skills,
               collect(DISTINCT pr.name) AS projects,
               collect(DISTINCT t.name) AS trainings,
               collect(DISTINCT {type: f.type, content: f.content}) AS feedbacks,
               collect(DISTINCT a.reason) AS awards,
               collect(DISTINCT pe.reason) AS penalties
        """

        with self.driver.session() as session:
            result = session.run(query, employee_id=employee_id).single()
            if not result:
                return None

            # 피드백 정리
            feedbacks = {}
            for fb in result['feedbacks']:
                if fb['type'] and fb['content']:
                    feedbacks[fb['type']] = fb['content']

            return EmployeeDetail(
                employee_id=result['employee_id'],
                name=result['name'],
                department=result['department'],
                position=result['position'],
                job_series=result['job_series'],
                hire_date=str(result['hire_date']) if result['hire_date'] else '',
                tenure_years=result['tenure_years'] or 0,
                performance_score=result['performance_score'] or 0,
                project_count=result['project_count'] or 0,
                training_hours=result['training_hours'] or 0,
                award_count=result['award_count'] or 0,
                penalty_count=result['penalty_count'] or 0,
                skills=[s for s in result['skills'] if s],
                projects=[p for p in result['projects'] if p],
                trainings=[t for t in result['trainings'] if t],
                feedbacks=feedbacks,
                awards=[a for a in result['awards'] if a],
                penalties=[p for p in result['penalties'] if p]
            )

    def get_departments(self) -> List[str]:
        """부서 목록 조회"""
        with self.driver.session() as session:
            result = session.run("MATCH (d:Department) RETURN d.name AS name ORDER BY name")
            return [record['name'] for record in result]

    def get_skills(self) -> List[str]:
        """역량 목록 조회"""
        with self.driver.session() as session:
            result = session.run("MATCH (s:Skill) RETURN s.name AS name ORDER BY name")
            return [record['name'] for record in result]

    def get_stats(self) -> Dict[str, Any]:
        """통계 정보 조회"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (e:Employee)
                WITH count(e) AS total_employees,
                     avg(e.tenure_years) AS avg_tenure,
                     avg(e.performance_score) AS avg_score
                MATCH (d:Department)
                WITH total_employees, avg_tenure, avg_score, count(d) AS total_departments
                MATCH (s:Skill)
                RETURN total_employees, total_departments, count(s) AS total_skills,
                       avg_tenure, avg_score
            """).single()

            return {
                'total_employees': result['total_employees'] or 0,
                'total_departments': result['total_departments'] or 0,
                'total_skills': result['total_skills'] or 0,
                'avg_tenure_years': round(result['avg_tenure'] or 0, 1),
                'avg_performance_score': round(result['avg_score'] or 0, 2)
            }


# 싱글톤 인스턴스
_service = None

def get_service() -> TalentRecommendationService:
    global _service
    if _service is None:
        _service = TalentRecommendationService()
    return _service
