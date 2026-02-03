"""직원 상세 페이지"""
import streamlit as st
import requests

st.set_page_config(
    page_title="직원 상세 - TalentKG",
    page_icon="👤",
    layout="wide"
)

API_BASE_URL = "http://localhost:8000"


def get_employee_detail(employee_id: str):
    """직원 상세 정보 조회"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/api/employees/{employee_id}",
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            st.error(f"직원을 찾을 수 없습니다: {employee_id}")
        else:
            st.error(f"API 오류: {response.text}")
    except Exception as e:
        st.error(f"오류 발생: {str(e)}")
    return None


def display_employee_detail(emp: dict):
    """직원 상세 정보 표시"""
    # 헤더
    st.title(f"👤 {emp['name']} ({emp['employee_id']})")

    # 기본 정보
    st.markdown("### 📋 기본 정보")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
        - **부서**: {emp['department']}
        - **직급**: {emp['position']}
        - **직렬**: {emp['job_series']}
        """)

    with col2:
        st.markdown(f"""
        - **입사일**: {emp['hire_date']}
        - **근속연수**: {emp['tenure_years']}년
        - **성과점수**: {emp['performance_score']}/5.0
        """)

    with col3:
        st.markdown(f"""
        - **프로젝트 수**: {emp['project_count']}개
        - **교육 시간**: {emp['training_hours']}시간
        - **수상/징계**: {emp['award_count']}회 / {emp['penalty_count']}회
        """)

    st.divider()

    # 보유 역량
    st.markdown("### 🔧 보유 역량")
    if emp.get('skills'):
        skills_html = " ".join([f"`{s}`" for s in emp['skills']])
        st.markdown(skills_html)
    else:
        st.info("등록된 역량이 없습니다.")

    st.divider()

    # 2단 레이아웃
    col1, col2 = st.columns(2)

    with col1:
        # 참여 프로젝트
        st.markdown("### 📁 참여 프로젝트")
        if emp.get('projects'):
            for project in emp['projects']:
                st.markdown(f"- {project}")
        else:
            st.info("참여한 프로젝트가 없습니다.")

        # 이수 교육
        st.markdown("### 📚 이수 교육")
        if emp.get('trainings'):
            for training in emp['trainings']:
                st.markdown(f"- {training}")
        else:
            st.info("이수한 교육이 없습니다.")

    with col2:
        # 수상 이력
        st.markdown("### 🏆 수상 이력")
        if emp.get('awards'):
            for award in emp['awards']:
                st.markdown(f"- 🏆 {award}")
        else:
            st.info("수상 이력이 없습니다.")

        # 징계 이력
        st.markdown("### ⚠️ 징계 이력")
        if emp.get('penalties'):
            for penalty in emp['penalties']:
                st.markdown(f"- ⚠️ {penalty}")
        else:
            st.success("징계 이력이 없습니다.")

    st.divider()

    # 피드백
    st.markdown("### 💬 피드백")

    feedbacks = emp.get('feedbacks', {})

    if feedbacks:
        tabs = st.tabs(list(feedbacks.keys()))
        for tab, (fb_type, content) in zip(tabs, feedbacks.items()):
            with tab:
                st.markdown(f"_{content}_")
    else:
        st.info("등록된 피드백이 없습니다.")


def main():
    # 뒤로가기 버튼
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← 목록으로"):
            if 'last_result' in st.session_state:
                st.switch_page("pages/1_recommend.py")
            elif 'search_result' in st.session_state:
                st.switch_page("pages/2_search.py")
            else:
                st.switch_page("app.py")

    # 직원 ID 확인
    employee_id = st.session_state.get('selected_employee_id')

    if not employee_id:
        st.warning("직원 ID가 지정되지 않았습니다.")

        # 직접 입력 옵션
        employee_id = st.text_input(
            "직원 ID 입력",
            placeholder="예: EMP_001"
        )

        if st.button("조회"):
            if employee_id:
                st.session_state['selected_employee_id'] = employee_id
                st.rerun()
        return

    # 직원 정보 조회
    with st.spinner("직원 정보를 불러오는 중..."):
        emp = get_employee_detail(employee_id)

    if emp:
        display_employee_detail(emp)

    # 다른 직원 조회
    st.divider()
    st.markdown("### 🔍 다른 직원 조회")
    new_employee_id = st.text_input(
        "직원 ID",
        placeholder="예: EMP_001",
        key="new_employee_id"
    )

    if st.button("조회", key="search_new"):
        if new_employee_id:
            st.session_state['selected_employee_id'] = new_employee_id
            st.rerun()


if __name__ == "__main__":
    main()
