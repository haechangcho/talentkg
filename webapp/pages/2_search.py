"""직원 검색 페이지"""
import streamlit as st
import requests
import pandas as pd
from typing import List

st.set_page_config(
    page_title="직원 검색 - TalentKG",
    page_icon="📋",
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


def search_employees(
    department: str = None,
    position: str = None,
    job_series: str = None,
    min_tenure: int = None,
    min_score: float = None,
    skills: List[str] = None
):
    """직원 검색 API 호출"""
    try:
        params = {}
        if department:
            params['department'] = department
        if position:
            params['position'] = position
        if job_series:
            params['job_series'] = job_series
        if min_tenure:
            params['min_tenure'] = min_tenure
        if min_score:
            params['min_score'] = min_score
        if skills:
            params['skills'] = ",".join(skills)

        response = requests.get(
            f"{API_BASE_URL}/api/employees",
            params=params,
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API 오류: {response.text}")
    except Exception as e:
        st.error(f"오류 발생: {str(e)}")
    return None


def main():
    st.title("📋 직원 검색")
    st.markdown("부서, 직급, 역량 등 조건을 지정하여 직원을 검색합니다.")

    # 검색 조건
    st.markdown("### 검색 조건")

    departments = get_departments()
    skills_list = get_skills()

    col1, col2, col3 = st.columns(3)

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

    col4, col5 = st.columns(2)

    with col4:
        min_tenure = st.number_input(
            "최소 근속연수",
            min_value=0,
            max_value=40,
            value=0
        )

    with col5:
        min_score = st.number_input(
            "최소 성과점수",
            min_value=0.0,
            max_value=5.0,
            value=0.0,
            step=0.1
        )

    selected_skills = st.multiselect(
        "필요 역량",
        options=skills_list,
        default=[]
    )

    # 검색 버튼
    col1, col2, col3 = st.columns([1, 1, 4])
    with col1:
        search_clicked = st.button("🔍 검색", type="primary", use_container_width=True)
    with col2:
        reset_clicked = st.button("🔄 초기화", use_container_width=True)

    if reset_clicked:
        st.rerun()

    # 검색 실행
    if search_clicked:
        with st.spinner("검색 중..."):
            result = search_employees(
                department=selected_dept if selected_dept != "전체" else None,
                position=selected_position if selected_position != "전체" else None,
                job_series=selected_job_series if selected_job_series != "전체" else None,
                min_tenure=min_tenure if min_tenure > 0 else None,
                min_score=min_score if min_score > 0 else None,
                skills=selected_skills if selected_skills else None
            )

        if result:
            st.session_state['search_result'] = result

    # 결과 표시
    if 'search_result' in st.session_state:
        result = st.session_state['search_result']

        st.markdown("---")
        st.markdown(f"### 검색 결과 ({result['total']}명)")

        employees = result.get('employees', [])

        if employees:
            # 데이터프레임으로 변환
            df = pd.DataFrame(employees)
            df['skills'] = df['skills'].apply(lambda x: ", ".join(x[:3]) if x else "")

            # 컬럼명 변경
            df = df.rename(columns={
                'employee_id': 'ID',
                'name': '이름',
                'department': '부서',
                'position': '직급',
                'job_series': '직렬',
                'tenure_years': '근속(년)',
                'performance_score': '성과점수',
                'skills': '주요 역량'
            })

            # 테이블 표시
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "ID": st.column_config.TextColumn("ID", width="small"),
                    "이름": st.column_config.TextColumn("이름", width="small"),
                    "부서": st.column_config.TextColumn("부서", width="medium"),
                    "직급": st.column_config.TextColumn("직급", width="small"),
                    "직렬": st.column_config.TextColumn("직렬", width="small"),
                    "근속(년)": st.column_config.NumberColumn("근속(년)", width="small"),
                    "성과점수": st.column_config.NumberColumn("성과점수", format="%.1f", width="small"),
                    "주요 역량": st.column_config.TextColumn("주요 역량", width="large"),
                }
            )

            # 직원 선택
            st.markdown("---")
            st.markdown("#### 직원 상세 보기")

            employee_options = {f"{e['name']} ({e['employee_id']})": e['employee_id'] for e in employees}
            selected_employee = st.selectbox(
                "직원 선택",
                options=["선택하세요"] + list(employee_options.keys())
            )

            if selected_employee != "선택하세요":
                employee_id = employee_options[selected_employee]
                if st.button("👤 상세 정보 보기"):
                    st.session_state['selected_employee_id'] = employee_id
                    st.switch_page("pages/3_detail.py")
        else:
            st.info("검색 조건에 맞는 직원이 없습니다.")


if __name__ == "__main__":
    main()
