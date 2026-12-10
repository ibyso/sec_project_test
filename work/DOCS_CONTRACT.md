# T0-04 docs/ 작성 공통 계약 (head_agent 확정, 2026-12-10)

> 2026-12-10 T0-04 작성 계약(D-014). 이후 docs 수정 시 §2 작성 원칙·§4 소유 배정을 기준으로 한다.

이 파일은 5개 작성 단위(A~E)가 함께 따르는 규칙이다. 다른 단위의 문서를 참조할 때는 아래 "고정 절 번호"와 "소유 배정"을 근거로 경로·절을 적는다(예: `docs/00_common.md` §6).

## 1. 원본과 읽기 규칙
- 유일한 원본: `C:\my_source\sec_project_test\saas_prd_and_architecture_v2_updated.md` (이하 PRD, 1,620줄). 다른 요구사항 문서는 참조하지 않는다.
- `archive/` 폴더는 열람·검색하지 않는다. PRD 본문이 `PRD_REVIEW_V2.md` 등 다른 파일을 언급해도 찾아 읽지 않고, 필요하면 §6 미결에 "PRD 외부 문서 참조(미확인)"로만 적는다.
- PRD는 Read 도구로 `offset`/`limit` **250줄 이하씩** 나눠 **1~1620줄 전부** 읽는다(1, 251, 501, 751, 1001, 1251, 1501). grep·발췌만으로 읽은 것으로 간주하지 않는다. 끝까지 읽지 못하면 작성하지 말고 읽은 범위를 보고하고 정지한다.
- 코드베이스 탐색·실행 환경 확인(포트·DB·Docker 등)은 하지 않는다. 설계 문서 작성만 한다.

## 2. 작성 원칙
- PRD에 없는 기능·필드·값·엔드포인트·오류 코드를 만들지 않는다. PRD가 정하지 않은 것은 문서의 "§6 미결·PRD 불명확" 절에 `미정(PRD 근거 없음)`으로 적는다.
- 모든 규칙·값 뒤에 근거를 단다: `(PRD §5.3 L281)` 형식(줄 번호는 PRD 실제 줄).
- 한 사실은 한 문서에만 둔다. 다른 문서 소유 내용은 `→ docs/xx.md §n` 참조 한 줄로 대신한다(아래 §4 배정표 기준).
- DDL은 PRD §6.2 원문을 **한 글자도 바꾸지 않고** 코드 블록(```sql)으로 옮긴다. `CREATE TABLE` 및 그 테이블에 딸린 `CREATE INDEX`/`CREATE UNIQUE INDEX`/`CREATE TRIGGER`/`ALTER TABLE`/`COMMENT`는 테이블 소유 문서에 둔다. `CREATE DOMAIN`, `CREATE FUNCTION`(trigger 함수), role·GRANT 문은 `02_db_core.md`에 둔다. PRD에 테이블과 무관한 기타 DDL 문장이 있으면 `02_db_core.md`에 둔다.
- PRD 내부 모순·누락·모호함을 발견하면 수정하지 말고 해당 문서 §6에 `PRD L번호 vs L번호: 내용` 형식으로 기록한다(이것이 "정합성 전수 검토"의 산출물이다). 특히 PRD §0 개정 결정(D01~D10)과 §13 대응 추적표가 본문(§4~§11)에 실제로 반영됐는지 자기 소유 범위에 대해 확인해 기록한다.
- 한국어로 쓴다. 식별자·기술 용어·enum·경로는 원문.
- 시간 표기 규칙 등 공통 규약은 PRD 그대로(`+09:00` 출력, Asia/Seoul).

## 3. 문서 형식

### 3.1 머리말(모든 문서 공통)
```
# <제목>

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §x.y(Lnnn~Lmmm), ...  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`
```

### 3.2 도메인 문서 절 구조(10, 20, 30, 40, 50, 60, 70, 90 — 고정)
- §1 범위·용어 (이 문서가 다루는 PRD 절, 모듈 경계)
- §2 DB (소유 테이블 DDL 원문, 상태 enum·전이표, 관련 TX ID 참조 → `docs/02_db_core.md` §6)
- §3 API (엔드포인트 표: `Method | Path(base 뒤 전체 경로) | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드)` + DTO 필드 표 + 비즈니스 규칙)
- §4 화면 (PRD §9.1의 해당 경로, 상태·문구 규칙; 공통 UI는 `docs/80_ui_common.md` 참조)
- §5 검증 기대값 (관련 PRD §11.1 TC ID별로 입력→기대 결과를 구체적으로; 검증 가능한 문장)
- §6 미결·PRD 불명확 (모순·누락·외부 참조·결정 필요 사항)
- 해당 절에 내용이 없으면 "해당 없음(사유)"로 남긴다. 절 번호는 바꾸지 않는다.

### 3.3 공통 문서 고정 절 번호
`docs/00_common.md`
- §1 문서 규칙 MUST/SHOULD/LATER, 개정 결정 D01~D10 요약(PRD §0)
- §2 제품 제약·언어·시간대(PRD §2.2)
- §3 지속성·외부 작업 공통 규약(PRD §3.3) — jobs/inbox/outbox/파일 상세는 `60` 참조
- §4 상태 전이 총칙·멱등·expected_version/row_version(PRD §4.3 총칙부) + `idempotency_records` DDL
- §5 API 공통 규약(PRD §7.1: base, 시간, 검증, Idempotency-Key, CSRF·Origin, no-store, 페이지네이션, PATCH, 비동기 202, 웹훅 200)
- §6 오류 표준·공통 오류 코드 카탈로그(PRD §7.1 표 + 본문 전체에 등장하는 오류 코드 전부를 모아 HTTP·의미·출처 L번호로 표기)
- §7 운영 한도(PRD §8.3의 수치 한도 전부: rate limit·업로드·AI 예산 등. Redis 장애 fail-closed 포함). 평가셋·출시 목표는 `70` 소유
- §8 고객 문구 원칙 → `docs/80_ui_common.md` §3 참조 한 줄만

`docs/01_architecture.md`
- §1 제품 개요(PRD §1, §2.1) §2 릴리스 경계·모듈 경계(PRD §2.3, §12 v2/v3 "구현하지 않음" 목록) §3 스택·구성도(PRD §3.1) §4 디렉터리·책임(PRD §3.2) §5 개발 환경·외부 대체물(PRD §3.1~3.2 내용만) §6 미결

`docs/02_db_core.md`
- §1 ERD·데이터 책임(PRD §6.1) §2 테이블 소유 문서 색인(43개, 아래 §4.2 표 그대로 + 각 PRD DDL 줄 범위) §3 DOMAIN §4 trigger 함수(정의 원문 + 적용 테이블 목록) §5 DB role·GRANT(`qb_retention`·`qb_cleanup`) §6 트랜잭션 TX01~TX14(PRD §6.3 원문 기준, 각 TX의 소유 도메인 문서 표기) §7 §6.3의 기타 권한·필수 규약 §8 마이그레이션 전략(PRD §14 "다음 산출물"·§6 관련 내용만) §9 미결

`docs/80_ui_common.md`
- §1 정보 구조·흐름도(PRD §9.1 공통부, 화면 경로 전체 목록과 소유 문서 표) §2 디자인 토큰·폰트·모션·접근성·모바일·카톡 인앱(PRD §9.2) §3 고객 문구 원칙(PRD §9.3) §4 검증 기대값(T19 등) §5 미결

`docs/95_test_release.md`
- §1 KPI·파일럿 검증(PRD §2.4) §2 필수 검증 T01~T21(PRD §11.1; 각 TC의 상세 기대값 소유 문서 경로 표기) §3 MVP 출시 게이트(PRD §11, §11.1) §4 6주 로드맵 단계 요약(PRD §11) §5 검수 71건 추적표(PRD §13 각 항목 → 반영 docs 경로·절) §6 테스트 디렉터리(PRD §3.2 tests 부분) §7 구현 전 확인 사항(PRD §14) §8 미결

## 4. 소유 배정 (단일 소유)

### 4.1 PRD 절 → 문서
| PRD 절 | 소유 문서 |
|---|---|
| §0 | 00 §1 |
| §1, §2.1, §2.3, §12 | 01 |
| §2.2 | 00 §2 |
| §2.4, §11, §11.1, §13, §14 | 95 |
| §3.1, §3.2 | 01 (tests 디렉터리는 95 §6) |
| §3.3 | 00 §3(총칙) + 60(jobs/inbox/outbox/lease/DLQ/파일 STAGED→READY 상세) |
| §4.1, §4.2 | 10 (OTP 공통 규칙은 10에 두고 검수 OTP 흐름은 50) |
| §4.3 | 총칙·멱등은 00 §4, 각 엔터티 상태 전이는 해당 도메인 문서 §2 (projects → 20) |
| §5.1 | 20 |
| §5.2 | 30 |
| §5.3 | 40 |
| §5.4 | 50 |
| §6.1, §6.2 공통부(DOMAIN·함수·role), §6.3 | 02 |
| §6.2 테이블 DDL | §4.2 표의 소유 문서 |
| §7.1 | 00 §5·§6 |
| §7.2~§7.8 | §4.3 표 |
| §8.1, §8.2, §8.3 평가셋·출시 목표 | 70 |
| §8.3 수치 한도 | 00 §7 |
| §9.1 | 공통 흐름은 80 §1, 각 화면은 §4.4 표 소유 문서 §4 |
| §9.2, §9.3 | 80 |
| §10.1~§10.3 | 90 |

### 4.2 테이블(43개) → 문서
| 문서 | 테이블 |
|---|---|
| 00_common | idempotency_records |
| 10_auth_tenant | users, beta_allowlist, workspaces, dev_sessions, oauth_attempts, portal_tokens, portal_sessions |
| 20_github_project_baseline | github_installations, projects, milestones, github_items, github_item_events, baselines, baseline_items |
| 30_focus_briefing | response_slots, focus_sessions, briefings, briefing_sources, briefing_withdrawals, briefing_share_events |
| 40_request_scope | client_requests, request_grants, request_attachments, request_items, scope_decisions, revision_ledger, request_messages, issue_operations |
| 50_review_signoff | review_versions, otp_challenges, review_events, signoffs, signoff_notes, pdf_artifacts, download_grants, otp_mail_secrets |
| 60_files_jobs_webhook | assets, webhook_inbox, jobs |
| 70_ai_pipeline | ai_runs |
| 90_security_privacy_ops | audit_logs, product_events |

PRD DDL에 위 목록에 없는 테이블이 있거나 목록의 테이블이 없으면 작성은 계속하되 보고서와 §6에 적는다.

### 4.3 API 엔드포인트 → 문서
(`P`=`/app/projects/{pid}`, `W`=`/app/workspaces/{wid}`, `Q`=`/portal/{public_id}`, 모두 base `/api/v1` 뒤)
| 문서 | 엔드포인트 |
|---|---|
| 10 | GET `/auth/github/login`, GET `/auth/github/callback`, POST `/auth/logout`, GET `/app/me`, GET/PATCH `W`, POST `P/portal-token/copy`, POST `P/portal-token/rotate`, POST `P/portal-token/revoke`, POST `Q/session/exchange`, POST `Q/session/logout` |
| 20 | POST `W/github/install-intent`, GET `/auth/github/install/callback`, GET `W/github/repos`, POST/GET `W/projects`, GET/PATCH `P`, POST `P/activate`, POST `P/status`, POST `P/discard`, POST `P/github/sync`, POST `P/github/reconnect`, GET `P/github/items`, PATCH `P/github/items/{iid}`, GET `P/milestones`, PATCH `P/milestones/{mid}`, GET/POST `P/baselines`, GET/PATCH `P/baselines/{bid}`, POST `P/baselines/{bid}/confirm`, POST `P/baselines/{bid}/discard`, GET `Q`(포털 홈, §7.8 첫 DTO 포함) |
| 30 | PRD §7.3 전부(GET/PUT `P/response-slots`, GET/POST `P/focus`, POST `P/focus/stop`, `P/briefings/*`), GET `Q/briefings`, GET `Q/briefings/{bid}` |
| 40 | PRD §7.4 중 `P/requests/*` 전부, POST `Q/requests/intake`, POST `Q/requests/{rid}/claim`, GET `Q/requests/{rid}`, POST `Q/requests/{rid}/submit`, POST `Q/requests/{rid}/cancel`, §7.8 공개 요청 DTO·공개 status 매핑 |
| 50 | PRD §7.5 전부, GET `Q/reviews/{vid}`, POST `Q/reviews/{vid}/signature`, POST `Q/reviews/{vid}/otp`, POST `Q/reviews/{vid}/approve`, POST `Q/reviews/{vid}/reject`, POST `Q/signoffs/{sid}/download-grant`, GET `Q/signoffs/{sid}`, GET `Q/signoffs/{sid}/pdf` |
| 60 | POST `P/assets/attachments`, GET `P/assets/{aid}/download`, GET `P/jobs/{jid}`, POST `Q/assets/attachments`, POST `/webhooks/github`, GET `/health/live`, GET `/health/ready`, 내부 CLI(`beta_allowlist` 등록, worker 재처리 등 PRD §7.7) |
| 90 | GET `P/audit`, POST `W/deletion-request` |

각 엔드포인트는 소유 문서 §3 표에 **정확히 한 번** 나타난다. 다른 문서에서 언급할 때는 표에 넣지 말고 본문에서 참조만 한다.

### 4.4 화면(PRD §9.1) → 문서
| 화면 | 문서 |
|---|---|
| `/app`, `/app/projects/new`, `/app/projects/{pid}`(설정·기준선·연결 상태), 포털 홈 `/p/{public_id}` | 20 (집중·next_check 표시부는 30 참조) |
| `/app/projects/{pid}/briefings`, 포털 브리핑 피드 | 30 |
| `/app/projects/{pid}/requests`, `/p/{public_id}/request/new`, `/p/{public_id}/requests/{rid}` | 40 |
| `/app/projects/{pid}/milestones`, `/p/{public_id}/reviews/{vid}`, `/p/{public_id}/signoffs/{sid}` | 50 |
| `/app/settings` | 90 |
| 로그인·랜딩 등 그 밖의 §9.1 화면 | 10 |
PRD §9.1에 위에 없는 화면이 있으면 가장 가까운 도메인 문서에 넣고 보고서에 적는다.

## 5. 산출물·로그·보고
- 초안 경로(T0-04 당시): 세션 scratchpad의 `docs_draft/`. 서브에이전트는 `docs/`·`work/`·`.claude/`·PRD를 수정하지 않고, head_agent가 검토 후 `docs/`로 옮긴다.
- 로그: `C:\my_source\sec_project_test\work\AGENT_LOG.md` 끝에 문서마다 한 줄 추가(기존 줄 수정 금지):
  `[에이전트명][YYYY-MM-DD HH:mm KST] S0-2 T0-04 <파일명> 초안 - <성공|실패|정지-오류|정지-결정> (-) : <특이사항 30자 이내>`
- 자체 검수(최대 2회): ① 배정된 테이블의 `CREATE TABLE` 문이 PRD와 바이트 동일한지 스크립트로 대조(`uv run python` 사용, bash의 `python`은 동작하지 않음) ② 배정 엔드포인트가 §3 표에 정확히 1회씩 있는지 ③ 근거 줄 번호 표기 여부 ④ PRD에 없는 내용을 추가하지 않았는지.
- 보고 형식: 0) 상태 1) 작성 파일과 줄 수 2) PRD 읽은 범위(구간별) 3) 자체 검수 명령과 결과 4) §6에 기록한 PRD 모순·누락 목록(요약) 5) 배정 계약과 맞지 않았던 점 6) 추가한 로그 줄.
