"""TalentKG Streamlit 메인 앱"""
import streamlit as st
import requests

# 페이지 설정
st.set_page_config(
    page_title="TalentKG - 시청 인재 추천 시스템",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API 설정
API_BASE_URL = "http://localhost:8000"


def check_api_health():
    """API 서버 상태 확인"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def get_stats():
    """통계 정보 조회"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/stats", timeout=10)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None


def main():
    # 헤더
    st.title("🏛️ TalentKG - 시청 인재 추천 시스템")
    st.markdown("GraphRAG 기반 지능형 인재 검색 및 추천 서비스")

    # API 상태 확인
    api_status = check_api_health()

    if not api_status:
        st.error("⚠️ API 서버에 연결할 수 없습니다. API 서버가 실행 중인지 확인하세요.")
        st.code("uvicorn webapp.api.main:app --reload --port 8000", language="bash")
        st.stop()

    st.success("✅ API 서버 연결됨")

    # 통계 정보
    stats = get_stats()
    if stats:
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("총 직원 수", f"{stats['total_employees']}명")
        with col2:
            st.metric("부서 수", f"{stats['total_departments']}개")
        with col3:
            st.metric("역량 항목", f"{stats['total_skills']}개")
        with col4:
            st.metric("평균 근속", f"{stats['avg_tenure_years']}년")
        with col5:
            st.metric("평균 성과", f"{stats['avg_performance_score']}점")

    st.divider()

    # 메인 콘텐츠
    st.markdown("""
    ### 사용 가이드

    **왼쪽 사이드바**에서 원하는 기능을 선택하세요:

    1. **🔍 인재 추천** - 자연어로 포지션 요구사항을 입력하면 AI가 적합한 인재를 추천합니다.
    2. **📋 직원 검색** - 부서, 직급, 역량 등 조건을 지정하여 직원을 검색합니다.
    3. **👤 직원 상세** - 특정 직원의 상세 프로필을 조회합니다.

    ---

    ### 시스템 소개

    TalentKG는 **Knowledge Graph**와 **GraphRAG** 기술을 활용하여 조직 내 인재를 효과적으로 검색하고 추천하는 시스템입니다.

    - **Vector Search**: 피드백 텍스트의 의미론적 유사성 검색
    - **Text2Cypher**: 자연어를 그래프 쿼리로 자동 변환
    - **GraphRAG**: LLM 기반 지능형 추천 및 근거 설명
    """)

    # 사이드바
    with st.sidebar:
        st.header("📌 빠른 검색")

        quick_query = st.text_input(
            "검색어 입력",
            placeholder="예: 프로젝트 관리 역량이 뛰어난 직원"
        )

        if st.button("🔍 검색", use_container_width=True):
            if quick_query:
                st.session_state['quick_query'] = quick_query
                st.switch_page("pages/1_recommend.py")
            else:
                st.warning("검색어를 입력하세요")

        st.divider()

        st.markdown("""
        ### 📊 시스템 정보
        - **Database**: Neo4j
        - **LLM**: GPT-4o
        - **Embedding**: text-embedding-3-small
        """)


if __name__ == "__main__":
    main()
