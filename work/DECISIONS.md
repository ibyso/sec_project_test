# DECISIONS

| ID | 영역 | 결정 | 이유 | 상태 |
|---|---|---|---|---|
| D-001 | 문서 | 원본 PRD 미수정, 결정은 DECISIONS·정정 계약은 docs/ | CONTEXT.md 원본 수정 금지 | 대체됨 → D-008 |
| D-002 | 환경 | Docker Desktop + compose로 PG16·Redis·MinIO·Mailpit·PDF 렌더러 | 로컬에 PG/Redis 없음, PRD §3.2 | 확정(설치는 실행 전 별도 승인) |
| D-003 | 구조 | 저장소 루트에 backend/·frontend/·infra/·tools/·docs/ | 에이전트 정의와 일치, 설계 기준 §3.2 | 확정 |
| D-004 | 데이터 | API 출력 `+09:00`, 입력 오프셋 필수, 검수 해시 정규화만 UTC | 프로젝트 CLAUDE.md 우선 | 확정 |
| D-005 | 설계 | V1 오류 수정 방향(Q08~Q16) | — | 대체됨 → D-007 |
| D-006 | 범위 | 첫 단계는 S1 기반까지, 단계별 승인 | 6주 일정 과밀 | 확정 |
| D-007 | 설계 | 오류 수정 방향은 `archive/prd_v2/PRD_REVIEW_V2.md` C절 권장안(Q01~Q26) | 2026-12-09 사용자가 권장안 적용본 등록 | 확정 |
| D-008 | 문서 | 설계 기준 = 루트 `saas_prd_and_architecture_v2_updated.md`(사용자 관리). 이전 PRD·검토는 `archive/prd_v2/` 보관. `docs/` 계약은 설계 기준에서 도출 | 2026-12-09 사용자 지시 | 확정 |
| D-009 | 운영 | git 기본 브랜치 `main`, 커밋은 사용자 요청 시에만 | Q19, 2026-12-09 첫 커밋 | 확정 |
