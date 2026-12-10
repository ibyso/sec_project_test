# 보안·개인정보·운영

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §2.1 M5(L64), §2.4 분석 이벤트 원칙(L87), §4.1 운영자 접근(L182), §6.2(L965~L986), §7.2 감사·삭제 행(L1184~L1185), §9.1(L1371), §10.1(L1401~L1416), §10.2(L1418~L1433), §10.3(L1435~L1440), §11.1 T18·T20(L1478, L1480)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 범위
- 보안 체크리스트 MUST 통제와 출시 전 법률·위탁 검토 (PRD §10.1 L1401~L1416).
- 데이터 분류·보존·삭제, 삭제 요청/계정 탈퇴, FK 역순 파기, legal hold, 백업 재파기 (PRD §10.2 L1418~L1433).
- 배포·CI·관측·SLO·복구 목표·운영자 경보·긴급 차단 (PRD §10.3 L1435~L1440).
- 감사 기록(`audit_logs`)과 분석 이벤트(`product_events`) 테이블, Owner 감사 조회·삭제 요청 API, `/app/settings` 화면.
- M5 "운영 필수: 서버 한도, 감사, 개인정보 정책, 백업/복구, 수동 fallback, 테스트" (PRD §2.1 L64).

### 1.2 모듈 경계 (참조)
- DB role `qb_retention`·`qb_cleanup` 정의·GRANT, 불변 트리거 함수 → `docs/02_db_core.md` §4·§5.
- 운영 수치 한도(rate limit·업로드·AI 예산·OTP·Redis 장애 fail-closed) → `docs/00_common.md` §7.
- 세션·포털 토큰·OTP 공통 규칙 → `docs/10_auth_tenant.md` §3.
- 파일 저장·업로드 검증·첨부 정리 worker·jobs/inbox 보존 동작 → `docs/60_files_jobs_webhook.md` §3.
- 증빙(검수·승인·PDF) 불변 보호 동작 → `docs/50_review_signoff.md` §3.
- AI 데이터 최소화·공급자 게이트 → `docs/70_ai_pipeline.md` §3.
- KPI 정의 → `docs/95_test_release.md` §1.
- 워크스페이스 조회·수정·로그아웃 API(`/app/settings`가 사용) → `docs/10_auth_tenant.md` §3.

### 1.3 보안 체크리스트 (PRD §10.1 L1403~L1414)

| 위험 | MUST 통제 | 근거 |
|---|---|---|
| IDOR/테넌트 교차 | §4 스코프 검사, composite FK, 테스트 계정 A/B 모든 endpoint, Worker scope | L1405 |
| 링크 유출 | fragment exchange, secret hash+KMS, no-store/no-referrer, log redaction, 회전과 session revoke, 카톡 preview 검증 | L1406 |
| CSRF/XSS | SameSite+Origin+CSRF, CSP `default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'`(필요한 로컬 자원 제한), HTML 금지/escape, URL scheme 검증 | L1407 |
| 웹훅/외부 이벤트 | HMAC, delivery dedupe, 제한 body size(초기 2MiB), durable ACK, 실패 대사 | L1408 |
| 저장소 | private ACL, encryption at rest, object version, 랜덤 key, size/magic byte/scan/reencode, 인증 후 짧은 URL, URL 로그 금지 | L1409 |
| PDF SSRF/LFI | 네트워크 차단, 외부 URL fetch 금지, 고정 템플릿, 폰트/서명 허용, CPU/memory/timeout | L1410 |
| 비밀 관리 | GitHub private key, OAuth secret, OTP pepper, KMS, DB, LLM/mail key 분리·rotation·최소 권한, repo/.env commit 금지 | L1411 |
| 외부 AI | §8 데이터 최소화, 전송/보존 정책 확인, no tools, 제한·검증, 실패 수동 처리 | L1412 |
| 개인 승인 | OTP 목적/대상/세션/버전 바인딩, 1회 사용, 비밀 비교 일정 시간, 속도 제한·감사 | L1413 |
| 로그 | request_id, scope pseudonymous ID, error code, latency만; token·OTP·raw request·GitHub 응답 본문·signed URL·prompt 전문 제외; debug prod 금지 | L1414 |

### 1.4 법률·위탁 검토 (출시 전, PRD L1416)
- 개인정보보호법(국외 이전 등) 및 전자서명법 관련 검토, 법률 자문 및 고객별 계약/NDA 확인.
- 이메일 공급자·LLM·스토리지·오류 모니터링의 위탁/리전/보존/재위탁 목록 작성, 전송 근거 및 필요 고지/동의 검토.
- 고객 데이터를 모델 학습에 사용하지 않는 계약/설정을 확인한 공급자만 허용(상품별 정책 확인).
- 처리방침, 권리 요청/탈퇴/열람·정정·삭제 대응 담당자 및 절차, 침해 대응·통지 기준 확정.
- 전자서명 효력·신원·법적 대표권·외부 위변조 방지에 대한 보장 문구 금지.

### 1.5 데이터 분류·보존표 (초기 정책 제안, 법률/계약 검토 후 확정 — PRD L1418~L1431)

| 데이터 | 접근 | 제안 보존 / 삭제 | 근거 |
|---|---|---|---|
| OAuth state/임시 token | 인증 서비스 | 10분/사용 후 삭제, verifier 암호화 | L1422 |
| dev/portal session | 인증 서비스 | 만료/철회 후 7일 내 purge(의존 grant 정리); 증빙/asset/challenge FK 참조 세션은 비활성 최소 식별 행만 보존, 관련 증빙과 함께 파기 | L1423 |
| OTP 코드 암호문 | mail worker | 발송 완료 또는 만료 즉시 삭제, 최장 10분; 작업 재시도는 삭제 전까지만 같은 challenge, 사용자 재발송은 새 challenge; challenge hash/시도 기록 30일, 승인/반려 FK 참조는 필요한 비밀 최소화 후 증빙 보존과 동일; download grant 만료 시 grant 및 비참조 challenge 정리 | L1424 |
| 미완료 접수 및 첨부 | Owner/해당 receipt | INTAKING 24h 만료, 취소/만료 후 7일 내 삭제; 첨부 참조 해제 후 미참조 READY ATTACHMENT는 `qb_cleanup` 정리 worker가 삭제 | L1425 |
| GitHub 캐시/계약·발행·요청 원문·첨부 | Owner 및 제한 공개 | 프로젝트 운영기간 + 종료 후 180일; 증빙 관련 참조는 해당 증빙 보존기간까지 최소 필요 데이터만 | L1426 |
| 승인·검수 버전·서명·PDF·IP/UA | Owner/해당 승인자, IP/UA 내부만 | 종료 후 3년 제안, 법률/계약 검토 후 변경; 법적 보존/분쟁 hold 시 범위·기한 기록 | L1427 |
| 작업/inbox/멱등 | 운영 | 미참조 성공 작업 및 수신함 30일/멱등 24h, 실패 해결 후 30일; `ai_runs` 비용 집계 1년(개인정보 최소), 참조 jobs는 1년간 최소 행 보존(payload 비움) | L1428 |
| audit/log | 제한 운영자 | 보안 로그 90일, 증빙 관련 audit는 증빙 보존에 맞춤(민감 전문 없음) | L1429 |
| 분석 이벤트 | Owner/운영 | 180일 후 익명 집계만 | L1430 |
| 백업 | 제한 복구 계정 | DB PITR 7일, 일일 암호화 백업 30일, 객체 버전 30일(증빙 보존정책과 별개). 삭제 데이터는 백업 복구 후 파기 목록 재적용 | L1431 |

### 1.6 배포·관측·복구 (PRD §10.3)
- **환경 분리**: staging/prod 별도 DB/Redis/object bucket/LLM/mail/GitHub App key, 실제 고객 데이터 테스트 환경 복제 금지 (L1437).
- **CI**: lint, typecheck, unit, integration(PG16/Redis), OpenAPI diff, migration test, e2e, secret scan, dependency/container scan (L1437).
- **배포**: 확장→데이터 마이그레이션→호환 확인→축소. rollback/runbook 및 DB migration lock. Sentry 등 오류 수집에서 민감 payload scrub (L1437).
- **초기 SLO 목표(실측 후 확정)** (L1438):

| 지표 | 목표 |
|---|---|
| 비AI API(일반 조회) | p95 500ms |
| 가용성 | 99.5%/월 |
| webhook durable ACK | p95 2초 |
| 정상 sync 지연 | 15분 이내 |
| PDF 정상 생성 | 60초 이내 목표(비동기) |
| OTP 발송 요청 | 30초 이내 목표(메일 전달 보장 아님) |
| 부하 검증 | 동시 portal 20, 5개 파일럿; 수치 보장 아님 |

  장애로 초과 시 stale/pending/fallback 표기 (L1438).
- **복구 목표**: RPO 1h/RTO 4h(관리형 DB PITR·스토리지 versioning·복원 테스트 전 보장 금지). DB·객체 일관성/파일 digest/백업 복원, token 및 증빙 조회 재검증, 삭제 대상 재파기 (L1439).
- **운영자 경보** (L1439):

| 경보 | 조건 |
|---|---|
| 5xx | 5분 5% 이상 |
| queue | oldest > 10min |
| sync | stale > 30min |
| OTP/PDF | 실패율 급등 |
| AI | 80% 예산 |
| webhook | signature 오류 급증 |
| storage | 용량 80% |
| backup | 실패 |

  알림에서 고객 원문·secret 제외 (L1439).
- **긴급 차단**: 긴급 장애 시 외부 AI/Issue 쓰기/검수 승인 기능을 서버에서 차단하고 열람·원문 접수를 가능한 범위에서 유지(데이터 정합성 우선) (L1439).
- **외부 서비스 변경 대응**: adapter interface, pinned API version/SDK, 테스트 계정, 공식 문서 변경 시 contract test. GitHub·메일·LLM·스토리지 API 실제 동작은 §11 Gate에서 검증 (L1440) → `docs/95_test_release.md` §3.

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`audit_logs` (PRD L965~L978)

```sql
CREATE TABLE audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id uuid REFERENCES workspaces(id),
  project_id uuid,
  actor_kind text NOT NULL CHECK(actor_kind IN ('OWNER','PORTAL','SYSTEM','OPERATOR')),
  actor_ref text,
  action text NOT NULL,
  target_ref text,
  metadata jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(metadata)='object'),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(workspace_id,project_id) REFERENCES projects(workspace_id,id),
  CHECK(project_id IS NULL OR workspace_id IS NOT NULL)
);
CREATE INDEX ix_audit_project_time ON audit_logs(project_id,created_at DESC);
```

`product_events` (PRD L979~L986)

```sql
CREATE TABLE product_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  event_type text NOT NULL,
  event_key text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,event_type,event_key)
);
```

- `audit_logs`의 불변 트리거 `immutable_row`(UPDATE/DELETE 거부, `qb_retention` DELETE만 허용)는 여러 테이블 대상 `DO` 블록이므로 → `docs/02_db_core.md` §4 (PRD L1002~L1012).
- 상태 enum 없음(두 테이블 모두 append 기록). `audit_logs.actor_kind` ∈ {OWNER, PORTAL, SYSTEM, OPERATOR} (L969).
- `audit_logs`는 `project_id`가 있으면 `workspace_id` 필수이며 `(workspace_id,project_id)` 복합 FK로 다른 workspace의 project 참조 불가 (L975~L976).
- `product_events`는 `(project_id,event_type,event_key)` UNIQUE로 중복 이벤트를 막는다 (L985).

### 2.2 감사 기록 규칙 (PRD 본문에서 감사 대상으로 명시된 행위)

| 행위 | 근거 |
|---|---|
| 서비스 운영자 접근: break-glass 승인·시간제한·감사, 일반 제품 관리자 UI 없음 | L182 |
| Owner 포털 링크 '링크 복사'(암호문 복호화) | L190, L1181 |
| 요청 receipt 분실 시 폐기·재발급 | L193, L1215 |
| 승인 증빙 저장소 변경 제한·감사 | L312 |
| 개인 승인(OTP) 속도 제한·감사 | L1413 |
| 증빙 삭제 전 승인된 파기 기록을 별도 제한 감사 저장소에 기록 | L1433 |

- 감사 metadata에 민감 전문을 넣지 않는다(증빙 관련 audit는 민감 전문 없음) (L1429). 로그 제외 항목(token·OTP·raw request·signed URL·prompt 전문)은 §1.3 로그 행 적용 (L1414).
- Owner 조회는 마스킹된 감사 이벤트만 (L1184).

### 2.3 분석 이벤트 규칙
- 개인 메시지 본문을 분석 이벤트에 저장하지 않는다 (L87).
- 180일 후 익명 집계만 남긴다 (L1430).

### 2.4 삭제·파기 절차 (PRD L1433)
1. 삭제 요청/계정 탈퇴: 사용자 접근·토큰 즉시 철회, DB/객체 삭제 대상 목록·법적 보존 예외 검토, 요청자에게 범위·예정 정책 안내.
2. 보존 중 증빙은 앱이 수정하지 않고 별도 보존 계정만 기간 만료 및 승인된 파기 수행.
3. FK 역순 삭제: `download_grants` → PDF(`pdf_artifacts`)/`signoff_notes`/`signoffs` → `review_events`/challenges(`otp_challenges`) → `review_versions` → 자식 데이터 → `projects` 순서 등. 보존 중 FK는 최소 참조 행 보존.
4. 서명 asset이 review를 참조하므로 signoffs 및 PDF 참조 해제 후 review 연결 asset을 먼저 파기한다.
5. `ai_runs`가 참조하는 jobs는 1년간 최소 행(payload 비움)으로 보존, 미참조 성공 작업만 30일 후 삭제.
6. 증빙 삭제 전 승인된 파기 기록을 별도 제한 감사 저장소에 남긴다.
7. 파기와 legal hold 정책을 IaC/운영 runbook에 구현해야 출시 가능.
8. 계정 비활성화와 물리 삭제를 구분. 보존 담당자 역할은 일반 앱/worker와 분리, 백업 파기 검증.
9. 일상 미참조 READY ATTACHMENT 정리는 `qb_cleanup` 정리 worker, SIGNATURE/PDF 및 증빙 파기는 `qb_retention`만 수행. `qb_retention`의 임의 UPDATE는 금지 (role 정의 → `docs/02_db_core.md` §5).
10. 프로젝트 종료·삭제 시 파일/증빙 법적 보존·정리와 충돌하지 않도록 project lock (TX14 → `docs/02_db_core.md` §6, PRD L1121).

## §3 API

공통 규약·공통 오류(401/403 CSRF_INVALID/404/409 IDEMPOTENCY_CONFLICT/422) → `docs/00_common.md` §5·§6.

### 3.1 엔드포인트

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| GET | `/app/projects/{pid}/audit` | Owner | 페이지 cursor(공통 규약) | Owner용 마스킹 감사 이벤트 목록 (L1184) | 200 | 공통 오류만(다른 테넌트 404, L182) |
| POST | `/app/workspaces/{wid}/deletion-request` | Owner | (PRD 미정, §6) | 소유권 재확인 후 삭제 요청 기록(증빙 보존 예외 안내) (L1185); 사용자 접근·토큰 즉시 철회, 삭제 대상·법적 보존 예외 검토 (L1433) | 202 (L1185) | 공통 오류만 |

### 3.2 DTO 필드
- 감사 이벤트 DTO: `audit_logs` 컬럼 중 Owner에게 반환할 필드·마스킹 규칙 미정(PRD 근거 없음, §6). 목록은 기본 20/최대 100, opaque cursor (L1129 → 00 §5).
- 삭제 요청 응답 DTO: 미정(PRD 근거 없음, §6). 비동기 작업은 202 + `job_id` 또는 도메인 상태 조회 URL 반환 규약 (L1129 → 00 §5).

### 3.3 비즈니스 규칙
1. `GET .../audit`는 자기 프로젝트만 조회. `WHERE project_id=:pid`와 workspace 조인 (L182, L1152).
2. `deletion-request`는 소유권 재확인 후 기록하며 응답·화면에서 증빙 보존 예외를 안내한다 (L1185). 기록 위치는 `workspaces.deletion_requested_at`(10 소유, L395)로 보이나 PRD 본문에 명시 없음(컬럼명 기반, §6 4번).
3. 삭제 실행은 §2.4 절차를 따르며 일반 공개 API가 아니라 내부 운영 절차(보존 계정)로 수행 (L1281, L1433).
4. 운영자 조치·보존 작업은 내부 CLI/관리된 job으로만, 일반 공개 API 없음 (L1281) → 내부 CLI 목록 `docs/60_files_jobs_webhook.md` §3.

## §4 화면

| 화면 / 경로 | 대상 | API 매핑 | 필수 UX 상태 | 근거 |
|---|---|---|---|---|
| `/app/settings` | Owner | workspace, logout, deletion-request | 개인정보 정책, 삭제/보존 안내, 결제 메뉴 없음 | L1371 |

- workspace·logout API → `docs/10_auth_tenant.md` §3, 결제 UI 금지 근거 → `docs/01_architecture.md` §2 (L76, L83).
- 삭제 요청 시 증빙 보존 예외 안내(L1185), 요청자에게 범위·예정 정책 안내(L1433).
- 공통 UI·문구 → `docs/80_ui_common.md` §2·§3.

## §5 검증 기대값

### T18 (PRD L1478)
| # | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| 18-1 | 브리핑·회신 Markdown에 raw HTML, `<script>`, `onerror`, `javascript:`/`data:` URL, 외부 이미지 | 렌더 결과에 실행 가능 HTML·외부 이미지 없음, URL은 https만 (Markdown 규칙 → `docs/70_ai_pipeline.md` §3.4) | L1324, L1407 |
| 18-2 | 모든 SPA 응답 헤더 | CSP `default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'` 포함 | L1407 |
| 18-3 | token·OTP·포털 secret·receipt secret·signed URL·prompt 포함 요청 처리 후 애플리케이션/웹 서버/APM/오류 수집 로그 검사 | 해당 값 0건, 로그 필드는 request_id·scope pseudonymous ID·error code·latency만; prod debug 비활성 | L188, L1414, L1437 |
| 18-4 | 신뢰하지 않는 proxy가 붙인 `X-Forwarded-For` | 클라이언트 IP로 채택하지 않음(신뢰 proxy 체인만) | L310, L1330 |
| 18-5 | IP·project·workspace 한도 초과 / NAT 뒤 다수 사용자 / 다중 IP 분산 요청 | 다축 한도에 따라 429 RATE_LIMITED + Retry-After; 수치 → `docs/00_common.md` §7 | L1147, L1330~L1331 |
| 18-6 | OTP 발급 폭주 | 재발송 60초·시간당 3회/프로젝트·이메일·IP 한도 초과 시 429(코드 미정, OI-028) → `docs/10_auth_tenant.md` §3 R7 | L194, L1336 |
| 18-7 | Redis 장애 중 공개 mutation·AI·OTP / 읽기 API | mutation·AI·OTP는 fail-closed 503; 읽기는 DB 권한 검증 하에 제공 가능 | L1338 |

### T20 (PRD L1480)
| # | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| 20-1 | 실제 PG16에 Alembic migration 적용 후 rollback | 둘 다 성공, 제약 테스트 통과 (마이그레이션 → `docs/02_db_core.md` §8) | L369, L1449 |
| 20-2 | DB PITR + 객체 버전 복원 리허설 | 복원 후 DB·객체 일관성, 파일 digest 일치, token·증빙 조회 재검증 통과 | L1439 |
| 20-3 | 파기 목록에 있던 데이터가 백업 복원으로 되살아남 | 파기 목록 재적용으로 다시 삭제 | L1431, L1439 |
| 20-4 | legal hold 대상 증빙의 보존기간 만료 | 파기되지 않음, hold 범위·기한 기록 존재 | L1427, L1433 |
| 20-5 | 증빙 파기 실행(`qb_retention`) | FK 역순(§2.4) 성공, 파기 전 별도 제한 감사 저장소에 파기 기록 | L1433 |
| 20-6 | Alembic 업그레이드 전 `qb_retention`·`qb_cleanup` 미생성 상태 | role 부재 오류가 불변 예외와 구분되어 보고됨 | L1001, L1104 |
| 20-7 | 일반 앱 role로 `audit_logs` UPDATE/DELETE, TRUNCATE/DDL | 거부(불변 테이블은 INSERT/SELECT만 GRANT) | L1009, L1104 |
| 20-8 | `qb_cleanup`으로 증빙(SIGNATURE/PDF READY, signoffs) 삭제 | 거부; 미참조 READY ATTACHMENT만 삭제 가능 | L1045~L1062, L1104 |
| 20-9 | `ai_runs`가 참조하는 성공 job 30일 경과 | 삭제되지 않고 payload 비운 최소 행으로 1년 보존; 미참조 성공 job만 30일 후 삭제 | L1428, L1433 |
| 20-10 | DEAD/실패 작업 수동 재처리 | 동일 작업 키 보존, 해결 전 자동 삭제 없음 | L163 |
| 20-11 | SLO 부하 측정(동시 portal 20, 5개 파일럿) | 비AI p95 500ms 등 §1.6 목표 대비 측정값 기록(목표치이며 보장 아님) | L1438 |

## §6 미결·PRD 불명확

1. **PRD L1184**: `GET P/audit`의 반환 필드·마스킹 규칙·필터 미정(PRD 근거 없음). (OI-124)
2. **PRD L971**: `audit_logs.action` 값 목록(감사 이벤트 카탈로그) 미정. §2.2 표는 본문 언급만 모은 것. (OI-124)
3. **PRD L982**: `product_events.event_type`/`event_key` 목록 미정. KPI(§2.4)와의 매핑 미정. (OI-125)
4. **PRD L1185**: `deletion-request` 입력·응답 DTO, 후속 처리 job 종류·상태 조회 방법 미정. 삭제 요청 철회 가능 여부 미정. (OI-126)
5. **PRD L1427·L1433**: legal hold의 "범위·기한 기록" 저장 위치(테이블) 없음. "별도 제한 감사 저장소"(L1433)의 실체 미정. (OI-022)
6. **PRD L1429 vs L1009**: `audit_logs`는 불변 트리거로 `qb_retention`만 DELETE 가능. 보안 로그 90일 정기 파기를 어느 프로세스(보존 계정)가 수행하는지, "보안 로그"와 "증빙 관련 audit" 구분 방법(컬럼) 미정. (OI-008)
7. **PRD L1430**: 180일 후 "익명 집계"를 저장할 구조 미정. (OI-127)
8. **PRD L1418**: 보존표 전체가 "초기 정책 제안, 법률/계약 검토 후 확정" — 확정 전 구현 기준값으로 쓸지 결정 필요. (OI-023)
9. **PRD L1433 "등"**: FK 역순 삭제 순서가 예시 수준("…순서 등")이며 40·30·20 도메인 테이블의 전체 순서 미정. (OI-128)
10. **PRD L1439**: 경보 "실패율 급등", "오류 급증"의 수치 기준 미정. (OI-129)
11. **PRD L1416·§14.2 L1616**: 법률 검토·처리방침은 PRD 외부 작업(미확인). (OI-024)
12. **§13 반영 확인**: DATA-04(§10.1~2), DATA-06(§10.3, §11), AUTH-05(§10.1), AI-07(§10.1), DATA-02(§10.1), DATA-03(§10.1)의 반영 위치는 본문(L1401~L1440)에 존재 확인. §0 D01~D10 중 이 문서 소유 범위에 직접 해당하는 결정은 없음(D07 데이터 최소화는 §10.1 외부 AI 행으로 반영 확인).
