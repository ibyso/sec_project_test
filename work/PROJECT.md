# 프로젝트 값 (근거: 설계 기준 PRD §3.1~3.2, DECISIONS D-008)

| 항목 | 값 |
|---|---|
| 이름·목적 | QuietBridge — GitHub 연동 비동기 진척 포털 & AI 스코프 방어 SaaS(MVP) |
| 설계 기준 | `saas_prd_and_architecture_v2_updated.md` (사용자 관리, 에이전트는 수정하지 않음) |
| 보관본 | `archive/prd_v2/` (이전 PRD·검토 문서, 수정 금지) |
| 백엔드 | Python 3.12(uv), FastAPI, SQLAlchemy Async 2.x, Alembic, ARQ |
| 프런트엔드 | React/Vite/TypeScript(npm), API 클라이언트 래퍼 `<S1에서 확정>` |
| DB | 개발 `quietbridge_dev` / 테스트 `quietbridge_test`(`TEST_DATABASE_URL`) — PG16 |
| 포트 | 백엔드 8000 / 프런트엔드 5173 |
| QA 업로드 경로 | `<미정>` |

## 완료 기준 명령 (S1에서 실제 실행으로 확정)

| 영역 | 명령 |
|---|---|
| 백엔드 테스트 | `cd backend && uv run pytest -q` |
| 마이그레이션 | `cd backend && uv run alembic upgrade head` (빈 테스트 DB, `qb_retention`·`qb_cleanup` role 선생성) |
| 앱 기동 확인 | `<S1에서 확정>` |
| 프런트엔드 | `cd frontend && npm run build`, `npm run lint` |
