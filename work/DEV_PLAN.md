# 전체 개발 계획 (T0-08)

> 근거: 설계 기준 PRD `saas_prd_and_architecture_v2_updated.md`(이하 PRD, 1~1621줄 전체 정독, 2026-12-10).  
> 범위: 개발 과정(단계)과 항목만 정의한다. 세부 계약은 `docs/` 개별 파일(§2, 초안 v1 작성 2026-12-10, 미결은 `docs/99_open_issues.md`)에 작성하며 이 문서는 그 경로만 참조한다.  
> 원칙: PRD에 없는 기능·값을 추가하지 않는다. PRD가 주차를 지정하지 않은 항목은 "배정(head_agent)"으로 표시한다(배정안 확정, D-011).  
> 프로젝트 값(스택·포트·DB·명령)은 `work/PROJECT.md`, 결정은 `work/DECISIONS.md`, 단계 현황은 `work/ROADMAP.md`를 따른다.

---

## 1. 개발 과정 개요

| 단계 | PRD 구간(§11) | 범위 요약 | 완료 조건(PRD §11) | 필수 검증(§11.1) |
|---|---|---|---|---|
| S0 | Gate 0 | 계약 `docs/` 작성, 결정·정책 검토, PoC 계획 | D01~D10 검토, P0 MVP 항목 설계 리뷰, 가용 인력·비용 확인 | — |
| S1 | Week 1 | 기반 인프라, OAuth/session/테넌트, DDL migration, design system, private repo·OTP/LLM PoC | 실제 PG16 migration/rollback, 교차 테넌트 테스트, 외부 권한/데이터 정책 확인 | T01, T02, (T20 migration 부분) |
| S2 | Week 2 | GitHub 연결/웹훅/대사, 프로젝트·포털 토큰·baseline·집중 | 신규 비공개/기준선 오염 방지, 회전/권한 해제/재오픈/누락 복구 E2E | T03~T08 |
| S3 | Week 3 | 브리핑 scheduler/초안·공개율·발행·카톡 공유 | 기간 경계/중복/숨김/철회, 카톡 인앱 복사/링크 테스트 | T09 |
| S4 | Week 4 | 무로그인 요청·receipt·항목/수정 원장/회신/Issue 작업 | AI 장애 접수, 혼합 항목, 판정 원장, 원격 UNKNOWN 대사, 인젝션 테스트 | T10~T12, (T17 인젝션) |
| S5 | Week 5 | 버전 검수·OTP·서명·PDF·반려/재검수 | 경쟁 승인·만료·해시·PDF 실패/복구, 불변 DB/파일, 양측 다운로드 | T13~T15 |
| S6 | Week 6 | 통합 QA·보안·복구·**실제 악성코드 스캔 검증**·무료 베타 준비 | MVP 출시 게이트 전부 통과 후 파일럿 5명 온보딩, KPI 측정 시작 | T01~T20 전체 |
| 베타 이후 | — | 최소 2주 실사용 검증 | 지표 평가/지원·원가 개선, v2 결제 진입 결정 | T21 |

- 6주는 일정 목표이며 보장이 아니다(D10, §11). 단계마다 보고·승인 후 다음 단계로 간다(D-006).
- 첫 개발 범위는 S1 기반까지다(§11, D-006).
- S6 출시 게이트 전 "실제 악성코드 스캔 구현 및 T16 검증"은 `work/ROADMAP.md` 필수 조건으로 등록했다(§11, §8.3). 일정만 배정했고 구체적 검증 방식은 보류한다(D-012).
- 유료 결제(v2)와 기능 확장(v3)은 어느 단계에도 포함하지 않는다(§2.3, §12). 가짜 버튼, 선구현 테이블, 비활성 결제 코드, 미래 기능 전용 의존성도 금지한다.

---

## 2. `docs/` 세부 문서 구조 (D-013 확정, T0-04 초안 v1 작성 완료 2026-12-10, D-014)

작성 순서: 00_common → DB → API → 화면(`.claude/guides/CONTEXT.md` §3, PRD §0). 각 도메인 문서는 DB → API(경로·권한·DTO·오류 코드) → 화면 → 검증 기대값 순으로 작성한다.

| 파일 | 내용(PRD 출처) | 관련 TC |
|---|---|---|
| `docs/00_common.md` | 문서 규칙 MUST/SHOULD/LATER(§0), 제품 제약·언어/시간(§2.2), 지속성·외부 작업 공통 규약(§3.3), 상태 전이 총칙·멱등·expected_version(§4.3), API 공통 규약·오류 표준(§7.1), 운영 한도(§8.3), 고객 문구 원칙(§9.3) | T01, T18 |
| `docs/01_architecture.md` | 스택·구성도·디렉터리 책임·개발 환경(§3.1~3.2), 모듈 경계(§2.3) | — |
| `docs/02_db_core.md` | ERD·데이터 책임(§6.1), DOMAIN·trigger 함수·DB role(`qb_retention`·`qb_cleanup`)·GRANT(§6.2 공통부, §6.3 본문), TX01~TX14 목록(§6.3), 마이그레이션 전략 | T01, T14, T20 |
| `docs/10_auth_tenant.md` | 권한 매트릭스·스코프 조회(§4.1), 개발자 OAuth/세션(§4.2), 포털 토큰/세션·receipt·OTP 공통(§4.2), 인증·워크스페이스 API(§7.2 일부), 포털 session API(§7.6 일부) | T01~T03 |
| `docs/20_github_project_baseline.md` | M0: GitHub App 권한·설치 검증·허용 API/필드·웹훅·sync(§5.1), 프로젝트 상태(§4.3), 계약 기준선·공개 정책·진행률 산식(§5.1), 프로젝트/GitHub/기준선/포털 토큰 API(§7.2), 화면 `/app`·`/app/projects/new`·`/app/projects/{pid}`(§9.1) | T04~T07 |
| `docs/30_focus_briefing.md` | M1 집중·응답 슬롯·휴무·next_check_at(§5.2), M2 브리핑 기간·발행·정정·철회·공유(§5.2), API(§7.3), 화면 briefings·포털 홈(§9.1) | T08, T09 |
| `docs/40_request_scope.md` | M3 접수·질문 라운드·receipt·분석·항목 판정·수정 원장·회신·Issue operation(§5.3), API(§7.4, §7.6 요청부), 공개 DTO·공개 상태(§7.8), 화면 requests·request/new·requests/{rid}(§9.1) | T10~T12 |
| `docs/50_review_signoff.md` | M4 검수 버전 동결·JCS hash·승인/반려·서명·증빙 보호·PDF(§5.4), API(§7.5, §7.6 검수부), 화면 milestones·reviews·signoffs(§9.1) | T13~T15 |
| `docs/60_files_jobs_webhook.md` | 파일 업로드 STAGED→READY·첨부 제한(§3.3-5, §8.3), jobs/inbox/outbox·lease·재시도·DLQ(§3.3-1~4), 웹훅·health·내부 CLI(§7.7) | T05, T15, T16 |
| `docs/70_ai_pipeline.md` | LLMService·입력/출력 계약·3개 파이프라인 스키마(§8.1~8.2), AI 한도·비용 예약(§8.3, TX13), 한국어 평가셋·출시 목표(§8.3) | T17 |
| `docs/80_ui_common.md` | 정보 구조(§9.1 흐름도), 디자인 토큰·폰트·모션·접근성·모바일·카톡 인앱(§9.2), 고객 문구(§9.3) | T19 |
| `docs/90_security_privacy_ops.md` | 보안 체크리스트(§10.1), 데이터 분류·보존·삭제(§10.2), 배포·관측·SLO·복구·경보(§10.3) | T18, T20 |
| `docs/95_test_release.md` | 필수 검증 T01~T21(§11.1), MVP 출시 게이트(§11.1), 검수 71건 추적(§13 참조), 테스트 디렉터리(§3.2) | 전체 |

- 문서 간 같은 사실은 한 곳에만 두고 나머지는 경로로 참조한다(`CONTEXT.md` §1).
- 구현 전 산출물(§14 "다음 개발 산출물"): §6 기준 Alembic migration과 실제 PG16 제약 테스트, §7 OpenAPI 3.1 명세와 생성 DTO, §11 테스트 스켈레톤.

---

## 3. 단계별 개발 항목

각 항목의 세부 계약은 `→` 뒤 docs 파일을 따른다. "배정(head_agent)"은 PRD가 주차를 지정하지 않은 항목이다.

### S0 — Gate 0: 계약·정책 확정 (현재)

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S0-1 | 전체 개발 계획(이 문서) | T0-08 | — |
| S0-2 | `docs/` 계약 작성(§2 표의 13개 파일), 권장안 반영 정합성 전수 검토 | §0, T0-04 | §2 |
| S0-3 | D01~D10 개정 결정 검토, P0 MVP 항목 설계 리뷰(§13의 P0 20건) | §11 Gate 0, §13 | `docs/95_test_release.md` |
| S0-4 | MVP 범위·보존/데이터 정책 확인 | §11 Gate 0, §10.2 | `docs/90_security_privacy_ops.md` |
| S0-5 | GitHub 권한/이메일/LLM PoC 계획 수립 | §11 Gate 0, §14.2-2·3 | `docs/20_…`, `docs/70_…` |
| S0-6 | 가용 인력·비용·인프라 예산, 이메일 공급자 선정 확인 | §11 Gate 0, §14.2-1 | — (사용자 확인) |
| S0-7 | 로컬 환경 준비(Docker Desktop + compose: PG16·Redis·MinIO·Mailpit·PDF 렌더러) | §3.2, D-002, T0-05 | `docs/01_architecture.md` — **사용자 지시로 보류(2026-12-10), 설치 승인 필요** |

### S1 — Week 1: 기반 (첫 개발 범위)

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S1-1 | 모노레포 골격: `backend/app/{core,models,schemas,api/v1,services,integrations,workers,templates/pdf}`, `backend/alembic`, `backend/tests/{unit,integration,contract,e2e,security}`, `frontend/src/{routes,features,components,lib,styles}`, `infra/`, `tools/`, `docker-compose.yml` | §3.2 | `docs/01_architecture.md` |
| S1-2 | core 공통: config, crypto, db, auth, scope, errors(오류 표준), clock(+09:00 출력·오프셋 필수 입력) | §3.2, §7.1 | `docs/00_common.md` |
| S1-3 | DDL migration: §6.2 전체(43개 테이블·DOMAIN·trigger, §4 데이터 목록) Alembic 작성, NOLOGIN role 사전 생성, 실제 PG16 적용/rollback·제약·trigger 순서/권한 테스트 | §6.2~6.3, §14 | `docs/02_db_core.md` |
| S1-4 | 개발자 인증: GitHub OAuth(state 256bit·10분·1회, PKCE S256), primary·verified 이메일, `beta_allowlist`, opaque dev session(12h idle/7d absolute), CSRF·Origin, 로그아웃 | §4.2, §7.2 | `docs/10_auth_tenant.md` |
| S1-5 | 워크스페이스: 로그인 시 1개 생성(UNIQUE owner), `GET /app/me`, `GET/PATCH W` | §2.2, §7.2 | `docs/10_auth_tenant.md` |
| S1-6 | 테넌트 격리: scope 조인 repository, 복합 FK, 404/403 규칙, 교차 테넌트 테스트(T01) | §4.1, §6.3 | `docs/10_auth_tenant.md` |
| S1-7 | `beta_allowlist` 등록 내부 CLI | §7.7 | `docs/60_files_jobs_webhook.md` — 배정(head_agent) |
| S1-8 | design system: 디자인 토큰·폰트 자체 호스팅·접근성 기본 | §9.2, §11 Week 1 | `docs/80_ui_common.md` |
| S1-9 | PoC: private repo GitHub App 권한, OTP 메일, LLM(공급자·데이터 정책) | §11 Week 1, §14.2 | `docs/20_…`, `docs/50_…`, `docs/70_…` |
| S1-10 | 멱등 처리(`idempotency_records`, Idempotency-Key, 동일 key·다른 payload 409) | §4.3, §6.3, §7.1 | `docs/00_common.md` — 배정(head_agent) |

검증: T01, T02, 실제 PG16 migration/rollback, 외부 권한/데이터 정책 확인.

### S2 — Week 2: GitHub·프로젝트·포털·기준선·집중

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S2-1 | jobs·webhook_inbox·outbox 공통(lease/lease_token, `FOR UPDATE SKIP LOCKED`, sweeper, 재시도·DLQ) | §3.3 | `docs/60_files_jobs_webhook.md` — 배정(head_agent, 웹훅이 최초 사용처) |
| S2-2 | GitHub App 설치(install-intent·callback 재검증·installation 귀속), repo 목록, installation token | §5.1, §7.2 | `docs/20_github_project_baseline.md` |
| S2-3 | 프로젝트 생성(DRAFT)·초기 sync·활성화(TX01)·상태 전이(PAUSE/RESUME/COMPLETE/ARCHIVE, TX14)·DISCARD | §4.3, §5.1, §6.3, §7.2 | 〃 |
| S2-4 | 웹훅 수신(HMAC·delivery dedupe·safe inbox·200 ACK), 이벤트 처리, 15분 증분·매일 전체 대사, tombstone, sync cursor, stale 표시/STALE·REVOKED 구분, reconnect | §5.1, §7.7 | 〃 |
| S2-5 | github_items/milestones 공개 설정(client_visible·client_title, expected_version) | §5.1, §7.2 | 〃 |
| S2-6 | 계약 기준선: DRAFT 생성(최초 기본값)·수정·확정(TX03)·SUPERSEDED·폐기, 신규 이슈 기본 비공개 | §5.1, §6.3, §7.2 | 〃 |
| S2-7 | 고객용 진행률 산식(C/N, half-up, N=0 null, stale)·NULL 완료 사유 경고·삭제 항목 안내 | §5.1 | 〃 |
| S2-8 | 포털 토큰 발급·copy(KMS 복호화·감사)·rotate·revoke(TX02), fragment session exchange, portal session, 포털 홈 GET | §4.2, §7.2, §7.6 | `docs/10_auth_tenant.md`, `docs/20_…` |
| S2-9 | 집중 모드·응답 슬롯·휴무/공지·next_check_at(TX04), 미확인 수 | §5.2, §7.3 | `docs/30_focus_briefing.md` |
| S2-10 | integrations: github, kms(개발용 로컬 키 envelope) | §3.2 | `docs/01_architecture.md` |
| S2-11 | 감사 기록(`audit_logs`), `GET P/audit` | §4.2, §7.2 | `docs/90_…` — 배정(head_agent, 링크 copy 감사가 최초 사용처) |
| S2-12 | 화면: `/app`, `/app/projects/new`, `/app/projects/{pid}`, `/p/{public_id}` | §9.1 | `docs/20_…`, `docs/30_…` |

검증: T03~T08.

### S3 — Week 3: 브리핑

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S3-1 | 관측 이벤트(`github_item_events`) 기록과 cutoff 직렬화 | §5.1~5.2 | `docs/30_focus_briefing.md` |
| S3-2 | 스케줄러(매분, job key, 놓친 예정 보충, 열린 초안 1개)·generate-draft(scheduled/manual/regenerate/정정)·TX05 | §5.2, §6.3, §7.3 | 〃 |
| S3-3 | LLMService 인터페이스·mock·수동 모드, BRIEFING 파이프라인, `ai_runs`·비용 예약(TX13) | §8.1~8.3 | `docs/70_ai_pipeline.md` — AI 공통부는 배정(head_agent, 최초 사용처) |
| S3-4 | 편집·발행(watermark)·폐기·철회·정정, copy-share(현재 링크 삽입)·mark-shared, 포털 브리핑 조회 | §5.2, §7.3, §7.6 | `docs/30_focus_briefing.md` |
| S3-5 | 화면: `/app/projects/{pid}/briefings`, 포털 공개 피드 | §9.1 | 〃 |

검증: T09(카톡 인앱 복사/링크 포함).

### S4 — Week 4: 요청·스코프

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S4-1 | 첨부 업로드(STAGED→READY, 형식·크기·magic byte·재인코딩·EXIF 제거, 악성코드 스캔 인터페이스), storage 어댑터 | §3.3-5, §8.3 | `docs/60_files_jobs_webhook.md` |
| S4-2 | 무로그인 접수(INTAKING·receipt·grant, TX06)·claim·INTAKE 질문 라운드(템플릿 ID)·submit/skip·cancel·24h 만료, Owner 수동 접수 | §5.3, §7.4, §7.6 | `docs/40_request_scope.md` |
| S4-3 | TRIAGE 분석(최대 10 항목, public_summary), 실패 시 ANALYSIS_FAILED·수동 항목, retry-analysis | §5.3, §8.2 | `docs/40_…`, `docs/70_…` |
| S4-4 | 항목 CRUD·판정(`scope_decisions` append-only)·수정 원장(`revision_ledger`, TX07) | §5.3, §6.3, §7.4 | `docs/40_request_scope.md` |
| S4-5 | 공식 회신(`request_messages`), 공개 요청 DTO·상태 매핑 | §5.3, §7.8 | 〃 |
| S4-6 | Issue operation(marker, UNKNOWN 대사·resolve, TX08), 항목/요청 close, mark-seen, rotate-receipt | §5.3, §6.3, §7.4 | 〃 |
| S4-7 | 접수·업로드·AI rate limit(§8.3), Redis 장애 시 fail-closed | §8.3 | `docs/00_common.md` |
| S4-8 | 화면: `/app/projects/{pid}/requests`, `/p/{public_id}/request/new`, `/p/{public_id}/requests/{rid}` | §9.1 | `docs/40_…` |

검증: T10~T12, 인젝션 테스트(T17 일부).

### S5 — Week 5: 검수·증빙

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S5-1 | 검수 버전 생성(TX09: 동결·JCS hash·이전 READY 자동 철회·동의 버전 422)·조회·withdraw | §5.4, §6.3, §7.5 | `docs/50_review_signoff.md` |
| S5-2 | OTP challenge(APPROVE/DOWNLOAD, HMAC·10분·5회·재발송 한도), 메일 어댑터·`otp_mail_secrets`·발송 작업 | §4.2, §3.3-3 | 〃 |
| S5-3 | 서명 업로드(PNG ≤1MiB)·승인(TX10, `signoffs`)·반려(`review_events`)·PAUSED 409 | §5.4, §7.6 | 〃 |
| S5-4 | PDF 비동기 생성(격리 WeasyPrint·한글 폰트·custom fetcher·TX12·generation), retry, 60초 signed URL | §5.4, §7.5~7.6 | 〃 |
| S5-5 | download grant(TX11, 승인 직후 10분 grant 예외), signoff 조회·정정 기록(`signoff_notes`) | §5.4, §7.5~7.6 | 〃 |
| S5-6 | 화면: `/app/projects/{pid}/milestones`, `/p/{public_id}/reviews/{vid}`, `/p/{public_id}/signoffs/{sid}` | §9.1 | 〃 |

검증: T13~T15.

### S6 — Week 6: 통합 QA·보안·복구·베타 준비

| ID | 항목 | 근거 | 세부 |
|---|---|---|---|
| S6-1 | **실제 악성코드 스캔 구현 및 T16 검증**(출시 게이트 필수). 일정만 배정, 검증 방식·도구 보류(D-012) | §8.3, §11 | `docs/60_files_jobs_webhook.md` |
| S6-2 | 보존·삭제: retention worker, `qb_cleanup` 첨부 정리, `qb_retention` 파기, FK 역순 삭제, legal hold, 백업 재파기, workspace 삭제 요청 API, `/app/settings` | §10.2, §7.2, §9.1 | `docs/90_security_privacy_ops.md` — 구현 시점 배정(head_agent) |
| S6-3 | 보안 체크리스트 전 항목(CSP·로그 redaction·신뢰 proxy 등) | §10.1 | 〃 |
| S6-4 | 배포·관측: staging/prod 분리, CI(lint·typecheck·unit·integration·OpenAPI diff·migration·e2e·secret/dependency/container scan), health, 경보, SLO 부하 측정, RPO/RTO 복구 리허설 | §10.3, §7.7 | 〃 |
| S6-5 | 한국어 AI 평가셋(injection 50+, 정상 50+)과 출시 목표 측정 | §8.3 | `docs/70_ai_pipeline.md` |
| S6-6 | 법률·정책: 개인정보보호법·전자서명법 검토, 처리방침, 위탁/리전 목록, 권리 요청 절차, 운영 대응 담당자 지정 | §10.1, §11.1, §14.2-4 | — (사용자·법률 검토) |
| S6-7 | MVP 출시 게이트 판정 | §11.1 | `docs/95_test_release.md` |

검증: T01~T20 전체.

### 베타 이후

파일럿 5개 프로젝트에서 최소 2주 실사용 검증(T21)하고, KPI(§2.4)·AI 원가를 기록해 v2 결제 진입 여부를 판단한다. `product_events`는 분석 이벤트 원장이다(개인 메시지 본문 저장 금지, §2.4·§10.2). 구현 시점은 배정(head_agent) 대상이다.

---

## 4. 데이터 범위 (PRD §6.2, 43개 테이블)

| 영역 | 테이블 | 단계 |
|---|---|---|
| 인증·테넌트 | users, beta_allowlist, workspaces, dev_sessions, oauth_attempts | S1 |
| GitHub·프로젝트 | github_installations, projects, milestones, github_items, github_item_events | S2 (events는 S3에서 사용) |
| 포털 | portal_tokens, portal_sessions | S2 |
| 집중 | response_slots, focus_sessions | S2 |
| 기준선 | baselines, baseline_items | S2 |
| 브리핑 | briefings, briefing_sources, briefing_withdrawals, briefing_share_events | S3 |
| 파일 | assets | S4 (서명 S5, PDF S5) |
| 요청·스코프 | client_requests, request_grants, request_attachments, request_items, scope_decisions, revision_ledger, request_messages, issue_operations | S4 |
| 검수·증빙 | review_versions, otp_challenges, review_events, signoffs, signoff_notes, pdf_artifacts, download_grants, otp_mail_secrets | S5 |
| 작업·운영 | webhook_inbox, jobs, ai_runs, idempotency_records, audit_logs, product_events | S1~S3(최초 사용처) |

- DOMAIN: `sha256_hex`, `nonempty_text`.
- trigger 함수: `touch_updated_at`(11개 테이블), `forbid_evidence_mutation`(9개 증빙 테이블), `protect_review_version`, `protect_frozen_record`(baselines·briefings·pdf_artifacts), `protect_ready_asset_record`, `protect_frozen_child`(baseline_items·briefing_sources), `protect_submitted_request`.
- DB role: `qb_retention`, `qb_cleanup`(NOLOGIN, 마이그레이션 전 사전 생성, 별도 인프라 마이그레이션으로 GRANT).
- 전체 DDL은 S1에서 한 번에 마이그레이션한다(§14 다음 산출물). 표의 단계는 기능 구현 단계를 뜻한다.
- 결제 테이블은 만들지 않는다(v2 후보 엔티티는 §12.1, v1 DDL 제외).

## 5. 외부 연동·워커 범위 (§3.2)

| 구분 | 항목 | 최초 단계 |
|---|---|---|
| integrations | github / kms / storage / llm / mail | S2 / S2 / S4 / S3 / S5 |
| workers | inbox/outbox, sync / briefing / triage / otp, pdf / retention | S2 / S3 / S4 / S5 / S6 |
| 개발 대체물 | KMS 로컬 키 파일 envelope, S3→MinIO, 메일→Mailpit, LLM mock, 개발용 GitHub App(사용자 등록), 웹훅 중계 도구(S2 직전 재확인) | S0-7 이후 |

## 6. 선행 확인·미결 사항

| 항목 | 근거 | 영향 단계 |
|---|---|---|
| 개발 인원·가용 시간·인프라 예산·이메일 공급자, 6주 재산정 | §14.2-1 | S0 |
| Docker Desktop 설치 승인, Windows 가상화·WSL2 가능 여부 | §3.2, D-002 | S0-7 → S1 |
| private repo GitHub App·카톡 인앱 fragment 실제 검증 | §14.2-2 | S1 PoC, S2 |
| LLM 공급자/모델·데이터 처리 계약·리전·한도(후보 우선순위는 사용자 지정) | §8.1, §14.2-3 | S1 PoC, S3 |
| 지정 이메일 검수 정책·개인정보/전자서명·보존기간 법률 검토 | §14.2-4 | S5, S6 |
| JCS 구현 라이브러리·test vector 선정 | §14.1 | S5 |
| 초기 정책값(활성 프로젝트 1개, 단일 Owner, 토큰·OTP 수명, AI 예산, 보존기간, SLO/KPI)은 제안값이며, 바꾸면 PRD·DDL·API·테스트를 함께 개정 | §2.2, §14.2-6 | 전체 |
| PRD 본문이 참조하는 `PRD_REVIEW_V2.md`의 현재 위치는 `archive/prd_v2/` | HANDOFF | S0 |
| 프런트 API 클라이언트 래퍼, QA 업로드 경로 미정 | `work/PROJECT.md` | S1 |
| 악성코드 스캔 검증 방식·도구 결정(일정은 S6 배정, ROADMAP 반영 완료) | §8.3, D-012 | S6 이전 |
