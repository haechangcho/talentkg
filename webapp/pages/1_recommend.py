"""인재 추천 페이지"""
import streamlit as st
import requests
from typing import Optional, List

st.set_page_config(
    page_title="인재 추천 - TalentKG",
    page_icon="🔍",
    layout="wide"
)

API_BASE_URL = "http://localhost:8000"


def get_departments() -> List[str]:
    """부서 목록 조회"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/departments", timeout=10)
        if response.status_code == 200:
            return response.json()['departments']
    except:
        pass
    return []


def get_skills() -> List[str]:
    """역량 목록 조회"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/skills", timeout=10)
        if response.status_code == 200:
            return response.json()['skills']
    except:
        pass
    return []


def recommend_talents(query: str, filters: dict = None, top_k: int = 5):
    """인재 추천 API 호출"""
    try:
        request_body = {
            "query": query,
            "top_k": top_k
        }
        if filters:
            request_body["filters"] = filters

        response = requests.post(
            f"{API_BASE_URL}/api/recommend",
            json=request_body,
            timeout=60
        )
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API 오류: {response.text}")
    except requests.exceptions.Timeout:
        st.error("요청 시간이 초과되었습니다. 다시 시도해주세요.")
    except Exception as e:
        st.error(f"오류 발생: {str(e)}")
    return None


def display_recommendation_card(rec: dict, rank: int):
    """추천 결과 카드 표시"""
    with st.container():
        # 헤더
        col1, col2 = st.columns([4, 1])
        with col1:
            st.markdown(f"### {rank}위: {rec['name']} (추천점수: {rec['score']:.0f}점)")
        with col2:
            if st.button("상세보기", key=f"detail_{rec['employee_id']}"):
                st.session_state['selected_employee_id'] = rec['employee_id']
                st.switch_page("pages/3_detail.py")

        # 기본 정보
        st.markdown(f"""
        📍 **{rec['department']}** / **{rec['position']}** / **{rec['job_series']}**
        📅 근속 {rec['tenure_years']}년 | ⭐ 성과 {rec['performance_score']} |
        """)

        # 역량
        if rec.get('skills'):
            skills_str = " ".join([f"`{s}`" for s in rec['skills'][:5]])
            st.markdown(f"🔧 **역량**: {skills_str}")

        # 프로젝트
        if rec.get('projects'):
            projects_str = ", ".join(rec['projects'][:3])
            st.markdown(f"📁 **프로젝트**: {projects_str}")

        # 추천 근거
        if rec.get('evidence'):
            st.markdown(f"""
            ---
            💬 **관련 피드백**: _{rec['evidence'][:200]}..._
            """)

        st.divider()


def main():
    st.title("🔍 인재 추천")
    st.markdown("포지션 요구사항을 입력하면 AI가 적합한 인재를 추천합니다.")

    # 검색 입력
    st.markdown("### 검색 조건")

    # 빠른 검색에서 넘어온 경우
    default_query = st.session_state.get('quick_query', '')
    if 'quick_query' in st.session_state:
        del st.session_state['quick_query']

    query = st.text_area(
        "포지션 요구사항",
        value=default_query,
        height=100,
        placeholder="예: 도시개발 프로젝트 PM 후보 추천. 7급 이상, 토목직렬 우대, 프로젝트관리 역량 필수"
    )

    # 필터 옵션 (확장 가능)
    with st.expander("🔧 필터 옵션 (선택)", expanded=True):
        col1, col2, col3, col4 = st.columns(4)

        departments = get_departments()
        skills = get_skills()

        with col1:
            selected_dept = st.selectbox(
                "부서",
                options=["전체"] + departments,
                index=0
            )

        with col2:
            selected_position = st.selectbox(
                "최소 직급",
                options=["전체", "9급", "8급", "7급", "6급", "5급", "4급"],
                index=0
            )

        with col3:
            selected_job_series = st.selectbox(
                "직렬",
                options=["전체", "행정", "토목", "전산", "건축", "환경", "사회복지", "세무", "회계"],
                index=0
            )

        with col4:
            top_k = st.slider("추천 인원 수", min_value=1, max_value=10, value=5)

        selected_skills = st.multiselect(
            "필요 역량",
            options=skills,
            default=[]
        )

    # 검색 버튼
    col1, col2 = st.columns([1, 5])
    with col1:
        search_clicked = st.button("🔍 추천 검색", type="primary", use_container_width=True)

    # 검색 실행
    if search_clicked:
        if not query.strip():
            st.warning("검색 조건을 입력하세요.")
            return

        # 필터 객체 생성
        filters = {}
        if selected_dept != "전체":
            filters["departments"] = [selected_dept]
        if selected_position != "전체":
            filters["min_position"] = selected_position
        if selected_job_series != "전체":
            filters["job_series"] = [selected_job_series]
        if selected_skills:
            filters["required_skills"] = selected_skills

        # 필터가 비어있으면 None으로
        if not filters:
            filters = None

        with st.spinner("🔄 AI가 적합한 인재를 분석 중입니다..."):
            result = recommend_talents(query, filters, top_k)

        if result:
            st.session_state['last_result'] = result

    # 결과 표시
    if 'last_result' in st.session_state:
        result = st.session_state['last_result']

        st.markdown("---")
        st.markdown("### 📋 추천 결과")

        # LLM 요약
        if result.get('summary'):
            with st.expander("💡 AI 분석 요약", expanded=True):
                st.markdown(result['summary'])

        # 추천 목록
        recommendations = result.get('recommendations', [])
        if recommendations:
            for rec in recommendations:
                display_recommendation_card(rec, rec['rank'])
        else:
            st.info("검색 조건에 맞는 후보가 없습니다.")


if __name__ == "__main__":
    main()
