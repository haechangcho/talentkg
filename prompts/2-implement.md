docs/plan.md 문서를 기준으로 실제로 구현하라.

구현 시 아래 순서를 반드시 따른다.

1. 프로젝트 루트에 Python 가상환경을 생성하고 활성화한다.

2. docs/plan.md의 Phase 4를 기준으로
   requirements.txt를 작성하고 필요한 라이브러리를 설치한다.

3. Neo4j 로컬 개발 환경을 구성한다.
   - Neo4j Desktop 또는 Docker 중 하나를 선택한다.
   - 데이터베이스 생성, 접속 정보 설정, 제약조건 생성까지 포함한다.

4. .env.example을 참고하여 .env 파일을 구성한다.
   - Neo4j 접속 정보
   - OpenAI API Key 환경변수 설정

5. plan.md에 정의된 Phase 순서에 따라
   notebooks/ 디렉토리 내 Jupyter Notebook을 구현한다.
   - 1_DataGenerator.ipynb
   - 2_GraphBuilder.ipynb
   - 3_TalentRetriever.ipynb

6. 각 단계마다 다음을 충족해야 한다.
   - 실행 가능한 코드
   - 중간 산출물 명확히 생성
   - 다음 단계로 바로 이어질 수 있는 상태 유지
