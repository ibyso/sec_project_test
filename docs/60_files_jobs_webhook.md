# 파일·작업 큐·웹훅 수신·운영 엔드포인트 (60_files_jobs_webhook)

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §3.1 구성 일부(L104, L115, L126), §3.3(L158~L164), §4.3 Job 행(L210), §5.1 웹훅 수신 항목(L224), §6.2 해당 DDL(L654~L672, L805, L902~L928, L1060~L1062), §6.3 TX12(L1119), §7.4 파일·작업 부분(L1226~L1228), §7.6 첨부(L1256), §7.7(L1273~L1281), §8.3 첨부 행(L1335), §10.1 웹훅·저장소 행(L1408~L1409), §10.2 작업/inbox 행(L1425, L1428, L1433), §11.1 T05·T15·T16(L1465, L1475~L1476)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 범위
- 작업 원장 `jobs`: claim(`FOR UPDATE SKIP LOCKED`)·lease/`lease_token` fencing·sweeper 재enqueue·재시도·DLQ (PRD §3.3 L160~L163).
- 웹훅 수신: 서명 검증·delivery dedupe·safe inbox 저장·처리 job 동시 commit·200 ACK (L160, L224, L1277).
- 파일 업로드: STAGED→READY, 형식/크기/magic byte/재인코딩/EXIF 제거/악성코드 스캔 인터페이스, private 저장소, 짧은 URL, 정리(TTL·`qb_cleanup`) (L164, L1335, L1409).
- health 엔드포인트, 내부 CLI 운영 경로 (L1278~L1281).

### 1.2 모듈 경계(다른 문서 소유 — 참조만)
- 지속성 공통 규약 총칙(도메인 변경+outbox 동시 commit 등) → `docs/00_common.md` §3
- 첨부 수치 한도(형식·크기·개수·픽셀·프로젝트 저장량), 접수·업로드 rate limit, Redis 장애 fail-closed → `docs/00_common.md` §7
- 웹훅 이벤트별 도메인 처리(issues/pull_request/milestone/installation 처리, tombstone, 재동기화, STALE/REVOKED) → `docs/20_github_project_baseline.md` §3 (PRD L224~L234)
- 요청 첨부 연결(`request_attachments`)·첨부 최대 3개 검사 → `docs/40_request_scope.md` §2
- 서명 PNG 업로드(POST `Q/reviews/{vid}/signature`), PDF 렌더링·`pdf_artifacts`·PDF 재시도 정책·signed URL 60초, OTP 메일 발송 작업 재시도 제약 → `docs/50_review_signoff.md`
- Issue 생성 UNKNOWN 처리 → `docs/40_request_scope.md` §2·§3
- AI 호출 재시도(총 2회)·`ai_runs` → `docs/70_ai_pipeline.md`
- trigger 함수 `touch_updated_at`·`protect_ready_asset_record`, role `qb_cleanup`·`qb_retention` → `docs/02_db_core.md` §4·§5
- 보존 기간 총괄·파기 절차 → `docs/90_security_privacy_ops.md`
- TX12 원문 → `docs/02_db_core.md` §6

### 1.3 용어
| 용어 | 정의 | 근거 |
|---|---|---|
| inbox | 웹훅 수신 기록(`webhook_inbox`). QUEUED → PROCESSED/DEAD 수신 기록만 관리, 처리는 jobs에 위임 | L160, L902~L911 |
| outbox | 도메인 변경과 같은 트랜잭션에 commit하는 후속 작업 기록 | L160, L115 |
| lease | 작업 claim 시 기록하는 점유 만료 시각(`lease_until`)과 점유 식별자(`lease_token`) | L161, L921~L922 |
| sweeper | Redis 큐 유실 시 DB에서 작업을 다시 enqueue하는 DB 기반 복구 처리 | L161 |
| DLQ | 재시도 한도 초과·영구 실패 작업. 상태/오류 코드를 운영자에게 노출(개인정보 제외) | L163 |
| STAGED / READY | 업로드 파일의 DB 선기록 상태 / 검증·저장 완료 상태 | L164, L658 |

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`assets` (+ 후속 ALTER, 트리거)

```sql
CREATE TABLE assets (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  kind text NOT NULL CHECK(kind IN ('ATTACHMENT','SIGNATURE','PDF')),
  status text NOT NULL CHECK(status IN ('STAGED','READY','FAILED')),
  object_key text NOT NULL UNIQUE,
  object_version text,
  content_type text NOT NULL,
  byte_size bigint CHECK(byte_size>0),
  content_sha256 sha256_hex,
  uploader_session_id uuid,
  review_id uuid, -- 서명 파일의 검수 버전 바인딩; 아래 ALTER로 복합 FK 추가
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id),
  FOREIGN KEY(project_id,uploader_session_id) REFERENCES portal_sessions(project_id,id),
  CHECK(status<>'READY' OR (byte_size IS NOT NULL AND content_sha256 IS NOT NULL)),
  CHECK((kind='SIGNATURE')=(review_id IS NOT NULL)),
  CHECK(kind<>'SIGNATURE' OR uploader_session_id IS NOT NULL)
);
ALTER TABLE assets ADD CONSTRAINT fk_asset_review FOREIGN KEY(project_id,review_id) REFERENCES review_versions(project_id,id);
CREATE TRIGGER protect_ready_asset BEFORE UPDATE OR DELETE ON assets FOR EACH ROW EXECUTE FUNCTION protect_ready_asset_record();
-- 일반 앱은 READY 삭제 불가. 첨부 정리 worker(qb_cleanup)는 TTL 및 도메인 미참조 확인 후
-- READY ATTACHMENT만 삭제 가능. SIGNATURE/PDF READY 파일 및 증빙 파기는 qb_retention 전용.
```

`webhook_inbox`

```sql
CREATE TABLE webhook_inbox (
  delivery_id text PRIMARY KEY,
  event_type text NOT NULL,
  installation_id bigint,
  repo_id bigint,
  safe_payload jsonb NOT NULL CHECK(jsonb_typeof(safe_payload)='object'),
  status text NOT NULL DEFAULT 'QUEUED' CHECK(status IN ('QUEUED','PROCESSED','DEAD')),
  received_at timestamptz NOT NULL DEFAULT now(),
  processed_at timestamptz
);
```

`jobs` (+ 인덱스)

```sql
CREATE TABLE jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid REFERENCES projects(id), -- 글로벌 sync/정리 작업은 NULL
  kind text NOT NULL,
  dedupe_key text NOT NULL UNIQUE,
  payload jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(payload)='object'), -- ID 위주, OTP는 암호문 참조
  status text NOT NULL DEFAULT 'QUEUED' CHECK(status IN ('QUEUED','RUNNING','SUCCEEDED','RETRY','DEAD')),
  attempts integer NOT NULL DEFAULT 0 CHECK(attempts>=0),
  run_after timestamptz NOT NULL DEFAULT now(),
  lease_until timestamptz,
  lease_token uuid,
  error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK(status<>'RUNNING' OR (lease_until IS NOT NULL AND lease_token IS NOT NULL))
);
CREATE INDEX ix_jobs_due ON jobs(run_after) WHERE status IN ('QUEUED','RETRY','RUNNING');
```

### 2.2 공통 트리거·role 적용(정의는 02 소유)
- `touch_updated_at` 적용 대상에 `jobs` 포함 (L991~L996) → `docs/02_db_core.md` §4.
- `protect_ready_asset_record`(L1043~L1059): READY 행은 UPDATE 불가·일반 앱 DELETE 불가. `qb_cleanup`은 READY ATTACHMENT 중 `request_attachments`·`signoffs`·`pdf_artifacts` 미참조 행만 DELETE 가능, 그 밖은 'attachment cleanup forbidden'. SIGNATURE/PDF READY 및 증빙 파기는 `qb_retention` 전용 (L1043~L1062) → `docs/02_db_core.md` §4·§5.

### 2.3 상태 전이

**jobs.status** (PRD §4.3 L210, DDL L918)

| 현재 | 이벤트 | 다음 | 근거 |
|---|---|---|---|
| (신규) | 도메인 트랜잭션과 함께 insert(`dedupe_key` UNIQUE) | QUEUED | L160, L916 |
| QUEUED / RETRY | 스케줄러가 `FOR UPDATE SKIP LOCKED`로 claim, lease·attempt 기록 | RUNNING | L161 |
| RUNNING | 성공 | SUCCEEDED | L210 |
| RUNNING | 외부 429/일시 장애, 재시도 한도 내 | RETRY | L163, L210 |
| RUNNING / RETRY | 재시도 한도 초과·영구 실패 | DEAD | L163, L210 |

- RUNNING은 `lease_until`, `lease_token` 필수 (DDL L926).
- lease fencing: 오래된 lease 보유자가 결과를 덮지 않도록 `lease_token` 조건부 갱신; 중복 도메인 반영 금지 (L161, L210).
- `ix_jobs_due`는 QUEUED/RETRY/RUNNING을 `run_after` 기준으로 조회 (L928).

**webhook_inbox.status**: QUEUED → PROCESSED / DEAD (L160, L908). 처리는 `dedupe_key=webhook:{delivery_id}` job에 위임 (L160).

**assets.status**: STAGED → READY (검증·저장 완료) / FAILED (L164, L658). READY는 `byte_size`, `content_sha256` 필수 (L669). READY 이후 변경 불가 (L1054~L1057).

### 2.4 DDL 외 규칙
- `assets.kind`: ATTACHMENT / SIGNATURE / PDF. SIGNATURE는 `review_id`와 `uploader_session_id` 필수 (L657, L670~L671). `review_id` 복합 FK는 ALTER로 추가 (L805).
- 객체 키는 UUID 기반 비밀 아닌 값, 버킷 공개 ACL 차단 (L164). 도메인에서 READY asset만 참조 (L164).
- 큐 메시지는 작업 ID만 포함; 처리 전 lease와 현재 도메인 상태 검증 (L161). `jobs.payload`는 ID 위주, OTP는 암호문 참조 (L917).
- Worker는 DB 작업의 scope를 재검증하며 클라이언트가 지정한 scope를 신뢰하지 않는다 (L182).
- `jobs.project_id`는 글로벌 sync/정리 작업이면 NULL (L914).

### 2.5 관련 트랜잭션 (원문 → `docs/02_db_core.md` §6)
| TX | 적용 | 근거 |
|---|---|---|
| TX12 | 파일/PDF: job lock + lease_token, domain version 검사, READY asset 생성 후 동일 scope 검증, READY artifact 보호 | L1119 |
| TX06 | 첨부 uploader/종류/READY/최대 3 검사(요청 접수 측) → `docs/40_request_scope.md` §2.5 | L1113 |

## §3 API

`P`=`/app/projects/{pid}`, `Q`=`/portal/{public_id}` (base `/api/v1` 뒤). 공통 규약·공통 오류 → `docs/00_common.md` §5·§6. "오류" 칸은 PRD가 해당 동작에 명시한 것만 적는다.

### 3.1 엔드포인트

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| POST | `P/assets/attachments` | Owner | multipart | 수동 접수용 첨부. STAGED 생성 → 검증·저장 → READY (L164, L1226) | 201 | 413 FILE_TOO_LARGE / 415 UNSUPPORTED_MEDIA (L1145; 사유별 매핑 미정, OI-031) |
| GET | `P/assets/{aid}/download` | Owner | — | 요청에 연결된 첨부만, 짧은 URL 발급 (L1227, L1230) | 200 | — |
| GET | `P/jobs/{jid}` | Owner | — | scope 검증 후 진행/오류 코드 반환 (L1228) | 200 | — |
| POST | `Q/assets/attachments` | Visitor | multipart | 현재 session을 uploader로 지정, STAGED → 검증·저장 → READY (L164, L1256) | 201 {asset_id} | 413 FILE_TOO_LARGE / 415 UNSUPPORTED_MEDIA (L1145; 사유별 매핑 미정, OI-031); 429 RATE_LIMITED (L1147, L1331) |
| POST | `/webhooks/github` | GitHub 서명(HMAC) | raw body, `X-Hub-Signature-256`, `X-GitHub-Delivery` | 서명·이벤트·delivery 검증 → safe inbox + 처리 job durable commit (L160, L224, L1277) | 200 | 잘못된 서명 401, 일시 DB 장애 503 (L1277) |
| GET | `/health/live` | 없음 | — | process 상태, 내부 정보 미노출 (L1278) | 200 | — |
| GET | `/health/ready` | 내부 네트워크/인증 제한 | — | DB 등 필수 연결 점검 (L1279) | 200 | 503 (L1279) |
| CLI | 내부 CLI(`beta_allowlist` 등록, worker 재처리, 보존, 계정 승인, 운영자 조치) | 운영자 | — | 내부 CLI/관리된 job으로만 수행, 일반 공개 API 없음 (L1281) | — | — |

### 3.2 웹훅 수신 규칙
1. `X-Hub-Signature-256`을 원시 body로 HMAC-SHA256 constant-time 비교 (L224).
2. `X-GitHub-Delivery`는 unique(`webhook_inbox.delivery_id` PK). 중복 delivery ID는 같은 결과로 ACK (L160, L224, L903).
3. event/install/repo 매핑 검증, 허용 필드만 `safe_payload`에 저장 (L224, L907).
4. inbox insert와 처리 job(`dedupe_key=webhook:{delivery_id}`)을 함께 commit 후 200 ACK (L160).
5. 원문 body는 서명 검증 메모리에서만 사용, 로그/DB 저장 금지 (L160).
6. 설치가 아직 workspace에 귀속되지 않은 설치 이벤트는 민감 payload 없이 수신 상태만 기록 (L224).
7. 제한 body size 초기 2MiB, durable ACK, 실패 대사 (L1408).
8. 이벤트별 처리 → `docs/20_github_project_baseline.md` §3.

### 3.3 작업 실행 규칙
1. 스케줄러가 DB에서 `FOR UPDATE SKIP LOCKED`로 claim하고 lease 만료/attempt 기록 (L161).
2. Redis 큐 유실 시 DB sweeper가 다시 enqueue. Redis는 유실될 수 있는 실행 가속 계층, DB가 작업 원장 진실의 원천 (L126, L161).
3. 수평 확장 시 DB 락·고유 키·lease 사용, 메모리 전용 락 금지 (L126).
4. 내부 결과는 작업별 dedupe key와 조건부 전이로 한 번만 적용. 외부 API를 exactly-once로 표현하지 않는다 (L162).
5. 재시도: 외부 429/일시 장애는 Retry-After 존중, 지수 백오프+jitter(최대 5회, 24h). 영구 4xx/정책 거부는 즉시 실패 처리. AI는 별도 최대 2회 총 호출(→ 70), PDF 최대 5회(→ 50) (L163).
6. DLQ 상태/오류 코드는 운영자에게 노출(개인정보 제외). 수동 재시도는 동일 작업 키 보존 (L163). 재처리는 내부 CLI/관리된 job으로만 (L1281).
7. 보존: 성공 작업/수신함 30일, 처리 중·실패는 해결 전 자동 삭제 금지 (L163). 실패 해결 후 30일 (L1428). `ai_runs`가 참조하는 jobs는 1년간 최소 행(payload 비움) 보존, 미참조 성공 작업만 30일 후 삭제 (L1428, L1433).
8. 운영자 경보 항목 중 queue oldest > 10min (L1439) → 경보 체계는 `docs/90_security_privacy_ops.md`.

### 3.4 파일 업로드 규칙
1. DB STAGED 레코드 먼저 생성 → 크기/형식 검증 후 저장 → DB READY 반영. 실패·중단 파일 24h 내 정리 (L164).
2. 검증 단계: 허용 형식 확인, magic byte 확인, 디코딩/재인코딩, EXIF 제거, 스캔. SVG/PDF/압축 파일 금지 (L1335). 수치(형식·크기·개수·픽셀·총량) → `docs/00_common.md` §7.
3. 악성코드 스캔: 개발 중에는 스캔 인터페이스를 우선 두고, S6 출시 게이트 전 실제 스캔 구현 및 T16 검증 필수 (L1335, L1444).
4. 저장소: private ACL, encryption at rest, object version, 랜덤 key, 인증 후 짧은 URL, URL 로그 금지 (L1409).
5. 첨부 열람·다운로드는 Owner만; Requester 조회권으로는 첨부를 볼 수 없다 (L176, L1230).
6. 정리: 첨부 참조 해제 후 미참조 READY ATTACHMENT는 `qb_cleanup` 정리 worker가 삭제; 취소/만료 접수의 첨부는 7일 내 삭제 (L1425, L1433). 승인 증빙 파일은 별도 보존 (L164) → `docs/50_review_signoff.md`.
7. 이미지 내용 AI 분석 없음 (L73).

### 3.5 DTO
- POST `Q/assets/attachments` 응답: `{asset_id}` (L1256).
- POST `P/assets/attachments` 응답 필드는 PRD에 명시 없음(§6 F-09).
- GET `P/jobs/{jid}` 응답: "진행/오류 코드"만 명시, 필드명 미정(§6 F-09).

## §4 화면

해당 없음(이 문서 소유 화면 없음). 첨부 업로드 UI는 `/p/{public_id}/request/new`(→ `docs/40_request_scope.md` §4)와 Owner 요청 화면에서 사용하며, 파일 업로드·앱 전환 후 복귀·새로고침 상태 복구 요건은 → `docs/80_ui_common.md` §2 (L1390).

## §5 검증 기대값

### T05 — 웹훅·작업 복구 (PRD L1465, 이 문서 범위)
1. 같은 `X-GitHub-Delivery`로 2회 POST → 두 번 모두 200, `webhook_inbox` 1행, `webhook:{delivery_id}` job 1행 (L160, L903, L916).
2. 서명 불일치 POST → 401, inbox·job 행 생성 없음 (L1277).
3. DB 일시 장애 중 POST → 503, ACK하지 않음 (L1277).
4. inbox·DB·로그 어디에도 원문 body 미저장; `safe_payload`에는 허용 필드만 (L160, L224).
5. 처리 worker를 RUNNING 중 강제 종료 → `lease_until` 경과 후 다른 worker가 재claim해 처리, 이전 `lease_token`으로의 결과 갱신은 0행 반영 (L161, L210).
6. Redis 데이터 전체 삭제 후 → DB sweeper가 QUEUED/RETRY 작업을 다시 enqueue해 처리 완료 (L161).
7. 외부 429(Retry-After 포함) → Retry-After 이후로 `run_after` 설정, 최대 5회·24h 이내 재시도, 초과 시 DEAD와 오류 코드 기록 (L163).
8. 역전·누락·설치 해제→복원·tombstone·STALE 구분 기대값 → `docs/20_github_project_baseline.md` §5.

### T15 — PDF 작업 측면 (PRD L1475, 이 문서 범위)
1. 같은 PDF job dedupe key로 중복 enqueue → job 1행, 산출물 1건 (L162, L916).
2. PDF worker kill → lease 만료 후 재claim, 이전 lease 보유자의 결과 미반영 (L161, TX12 L1119).
3. 재시도 한도 PDF 최대 5회 (L163). 렌더링 결과·generation·템플릿 기대값 → `docs/50_review_signoff.md` §5.

### T16 — 파일 (PRD L1476)
1. 확장자는 PNG이나 magic byte가 다른 파일 업로드 → 거부(413/415 매핑 미정, OI-031), READY 행 없음 (L1145, L1335).
2. 한도 초과 크기·픽셀 이미지 → 거부(413/415 매핑 미정, OI-031), READY 행 없음 (L1145, L1335; 수치 → `docs/00_common.md` §7).
3. SVG·PDF·압축 파일 → 거부(413/415 매핑 미정, OI-031), READY 행 없음 (L1335).
4. READY 저장본은 재인코딩되어 EXIF 없음 (L1335).
5. 다른 project의 asset 또는 다른 portal session이 업로드한 asset을 접수에 참조 → 거부 (L668, L1113).
6. 버킷 공개 ACL 접근 차단, 객체 직접 URL 비인증 접근 실패 (L164, L1409).
7. 만료된 짧은 URL 접근 실패; Requester·Visitor는 첨부 다운로드 불가, Owner만 가능; PDF 권한 → `docs/50_review_signoff.md` (L1230, L1409).
8. STAGED 상태로 남은 업로드는 24h 내 정리 (L164).
9. 실제 악성코드 스캔으로 테스트 악성 파일 차단(S6 출시 게이트 전) (L1335, L1444).
10. `qb_cleanup` role로 미참조 READY ATTACHMENT DELETE 성공; 참조된 ATTACHMENT·SIGNATURE·PDF DELETE는 'attachment cleanup forbidden' 예외; 일반 앱 role의 READY DELETE는 'frozen record' 예외 (L1043~L1062).

## §6 미결·PRD 불명확

| ID | 내용 | 근거 |
|---|---|---|
| F-01 | PRD L163 vs L918: §3.3은 "영구 4xx/정책 거부는 즉시 FAILED"라 하나 `jobs.status`에는 FAILED가 없음(QUEUED/RUNNING/SUCCEEDED/RETRY/DEAD). 즉시 DEAD로 볼지 결정 필요. → OI-100 | L163, L210, L918 |
| F-02 | "outbox"(L160, L115)에 해당하는 별도 테이블이 DDL에 없음. `jobs`가 outbox 역할을 하는지 PRD에 명시 없음. → OI-101 | L115, L160, L912~L928 |
| F-03 | `jobs.kind` 값 목록과 kind별 payload 스키마 미정(L140 workers 목록: inbox/outbox, sync, briefing, triage, otp, pdf, retention만 언급). dedupe key 형식도 `webhook:{delivery_id}`(L160), `briefing:{project_id}:{scheduled_at_utc}`(L252) 외 미정. → OI-102 | L140, L160, L252, L915 |
| F-04 | lease 기간 값, RUNNING lease 만료 시 RETRY/QUEUED 중 어느 상태로 되돌릴지, `attempts` 증가 시점, 백오프 기본 간격 미정. → OI-103 | L161, L163, L919~L922 |
| F-05 | `webhook_inbox`가 DEAD가 되는 조건, 처리 job이 DEAD일 때 inbox 동기화 방식 미정. → OI-104 | L160, L908 |
| F-06 | 악성코드 스캔 인터페이스(동기/비동기, 스캔 대기 상태 표현) 미정. `assets.status`에 스캔 중 상태가 없어 STAGED에서 스캔까지 마친 뒤 READY로 보는 것으로 해석되나 근거 없음. → OI-020 | L658, L1335 |
| F-07 | 첨부 다운로드 짧은 URL의 TTL 미정(PDF는 60초 L313로 명시). → OI-105 | L313, L1227, L1409 |
| F-08 | Owner 업로드(`P/assets/attachments`)는 portal session이 없어 `uploader_session_id` NULL로 기록되며 업로더 식별 컬럼이 없음. 감사 필요 여부 미정. → OI-106 | L664, L1226 |
| F-09 | `P/assets/attachments` 201 응답 필드, `P/jobs/{jid}` 응답 필드 미정. → OI-107 | L1226, L1228 |
| F-10 | 웹훅 잘못된 서명 401, body size(2MiB) 초과의 오류 코드 이름이 §7.1 카탈로그에 없음. → OI-033 | L1137~L1148, L1277, L1408 |
| F-11 | `/health/ready`의 "내부 네트워크/인증 제한" 구체 방식 미정. → OI-108 | L1279 |
| F-12 | 업로드 rate limit이 접수와 동일 버킷인지("접수·업로드" 한 행) 미정 → `docs/00_common.md` §7과 함께 결정 필요. → OI-009 | L1331 |
| F-13 | FAILED asset의 정리 시점·STAGED→FAILED 전이 조건 미정("실패·중단 파일 24h 내 정리"만 명시). → OI-007 | L164, L658 |
| F-14 | 업로드 거부(magic byte 불일치·SVG/PDF/압축·크기·픽셀 초과)의 413/415 매핑 미정. → OI-031 | L1145, L1335 |
| F-15 | 반영 확인: §13 GH-05(durable inbox/dedupe·재전송), DATA-02(private storage·파일 검증·TTL·인가 URL), DATA-05(DB inbox/outbox·lease·재시도·DLQ) 반영 위치(§3.3, §6.2, §8.3, §10.1)와 본문 일치. 단 DATA-05의 outbox는 F-02 참조. | L1551, L1583, L1586 |
