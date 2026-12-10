# 요청 접수·스코프 판정·회신·Issue 작업 (40_request_scope)

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §5.3(L278~L303), §4.2 개별 요청 항목(L193), §4.3 Request·Request item·Issue operation 행(L205~L207), §6.2 해당 DDL(L673~L784, L1099), §6.3 TX06~TX08·TX14(L1113~L1115, L1121), §7.4 요청 부분(L1206~L1225, L1230), §7.6 요청 부분(L1247, L1257~L1261), §7.8 공개 요청 DTO(L1297~L1305), §9.1 해당 화면(L1369, L1373~L1374), §9.3(L1395, L1397), §11.1 T10~T12(L1470~L1472)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 범위
- 고객(Visitor) 무로그인 요청 접수(INTAKING), receipt(요청별 비밀 조회권)·session grant, claim, 최대 1회 질문 라운드, submit(답변/skip)·cancel·24h 만료 (PRD §5.3-1~2 L282~L283, §4.2 L193).
- 개발자용 분석(TRIAGING → PENDING_REVIEW / ANALYSIS_FAILED)과 수동 항목 작성 (L284).
- 항목(`request_items`)별 최종 판정(`scope_decisions`)과 수정 사용 원장(`revision_ledger`) (L285).
- 항목별 공식 회신(`request_messages`) 발행 (L286).
- Issue 생성 작업(`issue_operations`)·marker·UNKNOWN 대사·resolve (L287).
- 항목 종료·요청 종료(CLOSED) (L288).
- 공개 요청 DTO와 공개 status 매핑 (L1297~L1305).

### 1.2 모듈 경계(다른 문서 소유 — 참조만)
- 포털 공용 세션·session exchange·CSRF, receipt를 포함한 포털 비밀 공통 규칙 → `docs/10_auth_tenant.md` §3 (PRD §4.2 L188~L193)
- 첨부 파일 업로드(STAGED→READY, 형식·magic byte·스캔)와 `assets` 테이블, jobs/outbox/lease/재시도 → `docs/60_files_jobs_webhook.md` §2·§3
- INTAKE·TRIAGE 파이프라인 입력·출력 스키마, 질문 템플릿, 인젝션 방어, AI 비용 예약 → `docs/70_ai_pipeline.md` §3
- 운영 한도 수치(접수·업로드·AI 한도 등) → `docs/00_common.md` §7
- 공통 오류 형식·코드 카탈로그 → `docs/00_common.md` §6, 멱등·`expected_version` → `docs/00_common.md` §4·§5
- 계약 기준선(`baselines`, `baseline_items`)·마일스톤·GitHub 연동 상태 → `docs/20_github_project_baseline.md` §2
- 프로젝트 상태별 쓰기 허용(ACTIVE만 신규 요청) 총칙 → `docs/20_github_project_baseline.md` §2 (PRD §4.3 L200)
- 고객 문구 원칙 공통 → `docs/80_ui_common.md` §3
- 트랜잭션 TX06/TX07/TX08/TX14 원문 → `docs/02_db_core.md` §6

### 1.3 용어
| 용어 | 정의 | 근거 |
|---|---|---|
| receipt / grant | 요청별 비밀 조회권과 그 session grant. 정의·수명·검증 규칙 → `docs/10_auth_tenant.md` §3 R6. 이 문서는 저장 컬럼(`receipt_hash`, `request_grants`)만 소유 | L193, L684, L694~L703 |
| INTAKING | 접수 시작 후 제출 전 상태. 원문·receipt가 먼저 저장됨 | L282, L677 |
| 질문 라운드 | AI 질문 최대 1회(0~2문장), 고객 응답 1회(최대 2,000자) | L283 |
| 항목(item) | 한 요청을 분리한 처리 단위. AI 제안 최대 10개 또는 Owner 수동 작성 | L284, L712~L732 |
| 판정(decision) | 항목별 `IN_SCOPE/OUT_OF_SCOPE/NEEDS_CLARIFICATION` append-only 기록 | L285, L733~L749 |
| 수정 원장(ledger) | 판정에 따른 수정 횟수 사용량 delta 기록 | L285, L750~L757 |
| 공식 회신(message) | Owner가 항목별로 발행하는 append-only 고객용 회신 | L286, L758~L767 |
| Issue operation | 항목별 GitHub Issue 생성 작업 기록(항목당 1개) | L287, L768~L784 |
| marker | Issue 본문에 넣는 UUID 기반 HTML comment `<!-- quietbridge-operation:... -->` (원격 대사용) | L287 |

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`client_requests` (+ 인덱스, 트리거)

```sql
CREATE TABLE client_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  source text NOT NULL CHECK(source IN ('PORTAL','OWNER_MANUAL')),
  status text NOT NULL DEFAULT 'INTAKING' CHECK(status IN ('INTAKING','SUBMITTED','TRIAGING','PENDING_REVIEW','ANALYSIS_FAILED','CLOSED','CANCELED','EXPIRED')),
  requester_name text CHECK(length(requester_name)<=100),
  raw_message nonempty_text NOT NULL CHECK(length(raw_message)<=4000),
  answer text CHECK(length(answer)<=2000),
  intake_questions jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(intake_questions)='array' AND jsonb_array_length(intake_questions)<=2),
  intake_question_status text NOT NULL DEFAULT 'PENDING' CHECK(intake_question_status IN ('PENDING','READY','SKIPPED','FAILED')),
  public_summary text,
  receipt_hash sha256_hex NOT NULL UNIQUE,
  receipt_revoked_at timestamptz,
  submitted_at timestamptz,
  seen_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id),
  CHECK ((status IN ('INTAKING','CANCELED','EXPIRED')) = (submitted_at IS NULL))
);
CREATE INDEX ix_request_inbox ON client_requests(project_id,status,created_at DESC);
CREATE TRIGGER protect_request_content BEFORE UPDATE ON client_requests FOR EACH ROW EXECUTE FUNCTION protect_submitted_request();
```

`request_grants`

```sql
CREATE TABLE request_grants (
  project_id uuid NOT NULL,
  request_id uuid NOT NULL,
  session_id uuid NOT NULL,
  receipt_hash_at_grant sha256_hex NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(request_id,session_id),
  FOREIGN KEY(project_id,request_id) REFERENCES client_requests(project_id,id),
  FOREIGN KEY(project_id,session_id) REFERENCES portal_sessions(project_id,id)
);
```

`request_attachments`

```sql
CREATE TABLE request_attachments (
  project_id uuid NOT NULL,
  request_id uuid NOT NULL,
  asset_id uuid NOT NULL UNIQUE,
  PRIMARY KEY(request_id,asset_id),
  FOREIGN KEY(project_id,request_id) REFERENCES client_requests(project_id,id),
  FOREIGN KEY(project_id,asset_id) REFERENCES assets(project_id,id)
);
```

`request_items`

```sql
CREATE TABLE request_items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  request_id uuid NOT NULL,
  milestone_id uuid,
  status text NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN','DECIDED','CLOSED')),
  category text NOT NULL CHECK(category IN ('BUG_REPORT','COPY_OR_UI_TWEAK','NEW_FEATURE','QUESTION','OTHER')),
  summary nonempty_text NOT NULL,
  urgency text NOT NULL DEFAULT 'UNSPECIFIED' CHECK(urgency IN ('URGENT','NORMAL','UNSPECIFIED')),
  requested_due_text text,
  source_excerpt text,
  ai_proposal jsonb CHECK(jsonb_typeof(ai_proposal)='object'),
  ai_baseline_id uuid,
  row_version bigint NOT NULL DEFAULT 1 CHECK(row_version>0),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id), UNIQUE(project_id,request_id,id),
  FOREIGN KEY(project_id,request_id) REFERENCES client_requests(project_id,id),
  FOREIGN KEY(project_id,milestone_id) REFERENCES milestones(project_id,id),
  FOREIGN KEY(project_id,ai_baseline_id) REFERENCES baselines(project_id,id)
);
```

`scope_decisions`

```sql
CREATE TABLE scope_decisions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  item_id uuid NOT NULL,
  baseline_id uuid NOT NULL,
  revision integer NOT NULL CHECK(revision>0),
  verdict text NOT NULL CHECK(verdict IN ('IN_SCOPE','OUT_OF_SCOPE','NEEDS_CLARIFICATION')),
  reason nonempty_text NOT NULL,
  evidence_item_ids jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(evidence_item_ids)='array'),
  revision_units smallint NOT NULL DEFAULT 0 CHECK(revision_units IN (0,1)),
  actor_id uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id), UNIQUE(project_id,item_id,id), UNIQUE(item_id,revision),
  FOREIGN KEY(project_id,item_id) REFERENCES request_items(project_id,id),
  FOREIGN KEY(project_id,baseline_id) REFERENCES baselines(project_id,id),
  CHECK(verdict='IN_SCOPE' OR revision_units=0)
);
```

`revision_ledger`

```sql
CREATE TABLE revision_ledger (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  decision_id uuid NOT NULL UNIQUE,
  delta smallint NOT NULL CHECK(delta IN (-1,0,1)),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,decision_id) REFERENCES scope_decisions(project_id,id)
);
```

`request_messages`

```sql
CREATE TABLE request_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  item_id uuid NOT NULL,
  decision_id uuid NOT NULL,
  body nonempty_text NOT NULL,
  actor_id uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,item_id,decision_id) REFERENCES scope_decisions(project_id,item_id,id)
);
```

`issue_operations`

```sql
CREATE TABLE issue_operations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  item_id uuid NOT NULL UNIQUE,
  decision_id uuid NOT NULL,
  status text NOT NULL CHECK(status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','UNKNOWN')),
  approved_title nonempty_text NOT NULL,
  approved_body nonempty_text NOT NULL,
  github_issue_number integer CHECK(github_issue_number>0),
  github_issue_url text,
  last_error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,github_issue_number),
  FOREIGN KEY(project_id,item_id,decision_id) REFERENCES scope_decisions(project_id,item_id,id),
  CHECK(status<>'SUCCEEDED' OR (github_issue_number IS NOT NULL AND github_issue_url IS NOT NULL))
);
```

### 2.2 공통 트리거 적용(정의는 02 소유)
- `touch_updated_at` 트리거 적용 대상에 `client_requests`, `request_items`, `issue_operations` 포함 (PRD L991~L996) → `docs/02_db_core.md` §4
- `immutable_row`(`forbid_evidence_mutation`) 적용 대상에 `scope_decisions`, `revision_ledger`, `request_messages` 포함 — UPDATE/DELETE 금지, `qb_retention` DELETE만 예외 (L1002~L1012) → `docs/02_db_core.md` §4
- `protect_submitted_request` 함수: `submitted_at`이 설정된 요청의 `raw_message, answer, intake_questions, submitted_at, project_id, source, requester_name` 변경 금지 (L1090~L1098) → `docs/02_db_core.md` §4. 이 테이블의 `CREATE TRIGGER protect_request_content`는 위 2.1에 둔다(L1099).

### 2.3 상태 전이

**client_requests.status** (PRD §4.3 L205, 흐름도 L290~L303, DDL L677)

| 현재 | 이벤트 | 다음 | 근거 |
|---|---|---|---|
| (신규, source=PORTAL) | 접수 시작(intake) — 원문·receipt·최초 grant 동일 트랜잭션 저장 | INTAKING | L282 |
| (신규, source=OWNER_MANUAL) | Owner 수동 등록 | SUBMITTED(즉시) | L282 |
| INTAKING | submit(action=ANSWER 또는 SKIP) — 원문·답변 동결 + 분석 작업 생성(한 트랜잭션) | SUBMITTED | L283, L292 |
| INTAKING | cancel | CANCELED | L283, L293, L1261 |
| INTAKING | 시작 후 24h 미제출 | EXPIRED | L283, L293 |
| SUBMITTED | 분석 진행 | TRIAGING | L284, L294 |
| TRIAGING | 분석 성공 | PENDING_REVIEW | L284, L295 |
| TRIAGING | 분석 실패 | ANALYSIS_FAILED | L284, L296 |
| ANALYSIS_FAILED | 수동 항목 작성 또는 재시도 | PENDING_REVIEW | L205, L297 |
| PENDING_REVIEW | 모든 항목 CLOSED 및 미완료 외부 작업 없음 | CLOSED | L288, L301 |

- 종단: CLOSED, CANCELED, EXPIRED. INTAKING에서만 CANCELED/EXPIRED 가능 (L205).
- `submitted_at`은 INTAKING/CANCELED/EXPIRED에서만 NULL (DDL CHECK L691).
- SUBMITTED 단계부터 원문 수정 금지 (L205, 트리거 L1090~L1099).
- AI 재시도는 Owner 최종 판정 이후 덮어쓰기 금지 (L205, L285).

**client_requests.intake_question_status**: `PENDING / READY / SKIPPED / FAILED` (DDL L682). 전이 규칙은 PRD에 명시 없음 → §6 U-03.

**request_items.status** (L206, DDL L717)

| 현재 | 이벤트 | 다음 | 근거 |
|---|---|---|---|
| OPEN | 최종 판정 확정 | DECIDED | L206, L285 |
| DECIDED | 항목 close(최종 판정 필요·작업 미완료 없음) | CLOSED | L206, L1224 |

- 확정 전(OPEN) 수정/분리 가능, 확정 후 정정 이력 append-only. 회신/Issue 상태는 항목 상태와 독립 (L206).
- 확정 항목 삭제 금지 (TX07 L1114). PATCH/DELETE는 OPEN만 (L1217).

**issue_operations.status** (L207, DDL L773)

| 현재 | 이벤트 | 다음 | 근거 |
|---|---|---|---|
| (신규) | Owner 확인 후 생성 요청 | QUEUED | L207, L287 |
| QUEUED | worker 실행 | RUNNING | L207 |
| RUNNING | 성공(번호·URL 저장) | SUCCEEDED | L207, L783 |
| RUNNING | 실패 | FAILED | L207 |
| RUNNING | 타임아웃·응답 불명 | UNKNOWN | L162, L287 |
| FAILED | 안전한 재시도 | QUEUED | L207 |
| UNKNOWN | 원격 조회/Owner 확인 | SUCCEEDED 또는 안전한 재시도 | L207 |

- UNKNOWN은 원격 대사/수동 확인 전 자동 재호출 금지; 모호하면 자동 생성 금지 (L162, L207).
- SUCCEEDED는 `github_issue_number`, `github_issue_url` 필수 (DDL L783).

### 2.4 DDL 외 불변 조건
- `scope_decisions`는 append-only, 정정은 신규 revision (`UNIQUE(item_id,revision)`) (L285, L745).
- `revision_units`는 0 또는 1이며 IN_SCOPE에서만 1 가능 (L742, L748). 버그 수정·확인 질문·범위 외·단순 문의는 원칙 0, 계약상 포함된 고객 변경에만 Owner가 1회 차감 (L285).
- `revision_ledger`: 결정 ID 기준 고유 이벤트(`decision_id UNIQUE`), 취소/정정은 상쇄 기록, project lock 하에서 합계 0~현재 확정 한도 (L285, L753). delta = 새 units − 직전 units (TX07 L1114).
- 새 기준선은 기존 사용량 유지; 한도 하향이 사용량보다 적으면 확정 금지 (L285) — 확정 처리는 → `docs/20_github_project_baseline.md` §3 (TX03 L1110).
- `issue_operations`는 항목당 1건(`item_id UNIQUE`), 프로젝트 내 Issue 번호 중복 금지 (L771, L781).
- 첨부는 READY asset만 참조, 요청당 최대 3개, 제출 후 attachment insert/update/delete 금지(보존 파기 제외) (L164, L282, TX06 L1113).

### 2.5 관련 트랜잭션 (원문 → `docs/02_db_core.md` §6)
| TX | 적용 | 근거 |
|---|---|---|
| TX06 | 접수·분석: project lock→request row, grant/session·첨부 검사, INTAKING에서만 답변/첨부 변경, AI 결과 조건부 반영 | L1113 |
| TX07 | 판정·회신: project lock→request_item, 현재 확정 baseline·근거 ID 검증, 결정+ledger 동시 저장, 0<=SUM<=한도 | L1114 |
| TX08 | Issue 등록: project lock→item→operation, 외부 호출은 commit 후, lease fencing, UNKNOWN 재대사, 작업 중 항목 판정 정정/종료 금지 | L1115 |
| TX14 | 프로젝트 종료 시 진행 중 접수·미확정 Issue operation 확인·정리 | L1121 |

## §3 API

`P`=`/app/projects/{pid}`, `Q`=`/portal/{public_id}` (base `/api/v1` 뒤). 공통 규약(Idempotency-Key, CSRF·Origin, no-store, 페이지네이션, `expected_version`, 오류 형식)은 → `docs/00_common.md` §5·§6. 아래 "오류" 칸에는 PRD가 해당 동작에 명시한 것만 적고, 공통 오류(401/403/404/409 VERSION_CONFLICT·IDEMPOTENCY_CONFLICT/422)는 생략한다. 포털 권한 표기: `Visitor`=유효 portal session, `R`=portal session + 해당 요청 receipt grant (L1247).

### 3.1 엔드포인트

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| GET | `P/requests` | Owner | 상태/unseen/페이지 | 요청 목록, 내부 요약 (L1210) | 200 | — |
| POST | `P/requests` | Owner | source=OWNER_MANUAL, raw_message, requester_name?, asset_ids? | 수동 접수(즉시 SUBMITTED)·receipt 발급 (L282, L1211) | 201 | — |
| GET | `P/requests/{rid}` | Owner | — | 원문·답변·AI 상태·하위 항목·공식 회신 조회. 읽기 표시 변경 없음 (L1212) | 200 | — |
| POST | `P/requests/{rid}/mark-seen` | Owner | — | 상세 확인 시 `seen_at` 설정 (L248, L1213) | 204 | — |
| POST | `P/requests/{rid}/retry-analysis` | Owner | — | 미확정 항목만 대상, 분석 실패/수동 재시도 (L1214) | 202 | 미정(OI-030) |
| POST | `P/requests/{rid}/rotate-receipt` | Owner | — | 기존 receipt 폐기, 새 조회 링크 1회 표시, audit (L193, L1215) | 200 | — |
| POST | `P/requests/{rid}/items` | Owner | category, summary, milestone_id?, urgency, due_text | 항목 수동 작성 (L284, L1216) | 201 | — |
| PATCH | `P/requests/{rid}/items/{iid}` | Owner | 수정 필드, expected_version | OPEN만 수정 (L1217) | 200 | OPEN 아님: 코드 미정(OI-027) |
| DELETE | `P/requests/{rid}/items/{iid}` | Owner | expected_version | OPEN만 삭제, 확정 항목 삭제 금지 (L1114, L1217) | 204 | OPEN 아님: 코드 미정(OI-027) |
| POST | `P/requests/{rid}/items/{iid}/decisions` | Owner | baseline_id, verdict, reason, evidence_item_ids, revision_units, expected_version | 판정 append + ledger delta 동시 저장 (L285, L1114, L1218) | 201 + ledger 잔여량 | 한도 초과·baseline 불일치: 코드 미정(OI-027) |
| POST | `P/requests/{rid}/items/{iid}/messages` | Owner | decision_id, body | 공식 회신 명시 발행(append-only) (L286, L1219) | 201 | — |
| POST | `P/requests/{rid}/items/{iid}/issue-operation` | Owner | decision_id, approved_title, approved_body | DECIDED 항목의 Issue 생성 작업 등록. 성공 이후 중복 호출은 동일 연결 반환 (L287, L1220) | 202 또는 기존 결과 | 409 ISSUE_UNKNOWN(UNKNOWN 상태) (L1143) |
| GET | `P/requests/{rid}/items/{iid}/issue-operation` | Owner | — | 상태/연결 정보 (L1221) | 200 | — |
| POST | `P/requests/{rid}/items/{iid}/issue-operation/reconcile` | Owner | — | UNKNOWN 대사 작업. 안전 확인 없는 retry 금지 (L1222) | 202 | — |
| POST | `P/requests/{rid}/items/{iid}/issue-operation/resolve` | Owner | 원격 Issue 번호 또는 확인 근거 | 원격 Issue 번호 연결 또는 확인 근거 첨부 후 재시도. 서버 원격 검증 (L1223) | 200/202 | — |
| POST | `P/requests/{rid}/items/{iid}/close` | Owner | — | 최종 판정 필요, 작업 미완료 없음 (L1224) | 200 | 조건 미충족: 코드 미정(OI-027) |
| POST | `P/requests/{rid}/close` | Owner | — | 모든 하위 CLOSED 검증 후 요청 CLOSED (L288, L1225) | 200 | 조건 미충족: 코드 미정(OI-027) |
| POST | `Q/requests/intake` | Visitor | raw_message, requester_name?, asset_ids[] | INTAKING 원문·receipt·최초 grant 저장, 질문 작업 outbox (L282, L1257) | 201 {rid, receipt_url, question_status} | 429 RATE_LIMITED(보안 rate limit) (L1147, L1338); 비ACTIVE 프로젝트: 코드 미정(OI-027) |
| POST | `Q/requests/{rid}/claim` | Visitor + receipt secret | body secret | scope 일치 확인 후 grant 저장 (L193, L1258) | 200 | 익명 비밀 불일치는 동일 일반 오류 (L1144), HTTP·코드 미정(OI-029) |
| GET | `Q/requests/{rid}` | R | — | 접수 질문/고객 요약/공식 회신, 상태 (L1259) | 200 (§3.2 공개 요청 DTO) | — |
| POST | `Q/requests/{rid}/submit` | R | action=ANSWER/SKIP, answer? | 원문·답변 동결, SUBMITTED 전이, 분석 작업 생성. 중복 submit은 동일 결과 (L283, L1260) | 200 {status:SUBMITTED} | 410 INTAKE_EXPIRED (L1144) |
| POST | `Q/requests/{rid}/cancel` | R | — | INTAKING만 취소 (L1261) | 204 | — |

### 3.2 DTO 필드

**POST `Q/requests/intake` 요청** (L1257)
| 필드 | 형식·제약 | 근거 |
|---|---|---|
| raw_message | 필수, 1~4,000자, 비어 있지 않은 텍스트 | L282, L679 |
| requester_name | 선택, 최대 100자 | L678 |
| asset_ids[] | 선택, 최대 3개, 현재 session이 업로드한 READY ATTACHMENT | L282, L1113 |

응답 201: `rid`, `receipt_url`(`/p/{public_id}/requests/{rid}#r={secret}`, 1회 표시), `question_status` (L193, L1257).

**POST `Q/requests/{rid}/submit` 요청** (L1260)
| 필드 | 형식·제약 | 근거 |
|---|---|---|
| action | `ANSWER` 또는 `SKIP` | L1260 |
| answer | action=ANSWER일 때, 최대 2,000자 | L283, L680 |

**공개 요청 DTO — GET `Q/requests/{rid}` 응답** (L1297~L1303)
| 필드 | 설명 | 근거 |
|---|---|---|
| request_id | 요청 UUID | L1299 |
| status | 공개 status(아래 매핑) | L1299, L1305 |
| submitted_at | ISO 8601 `+09:00` | L1299 |
| summary | 고객용 구조화 요약 | L1300 |
| replies[] | `message_id`, `body`, `published_at` | L1301 |

- 포함 범위: 해당 receipt 권한의 구조화 요약 및 공식 회신, 고객용 처리 상태만 (L286). 접수 질문 포함 (L1259).
- 노출 금지: 판정 사유·비용 추정·원문 감정 점수·GitHub 내부 링크(L286), 민감 첨부·내부 판정(L193), 내부 판정 진행 중/AI 실패(L1305), AI 스코프 제안(L1324).
- Portal DTO 테스트는 허용 필드의 정확한 집합 및 비공개 sentinel 검사로 회귀 방지 (L1305).

**공개 status 매핑** (L1305)
| 공개 status | 내부 상태 |
|---|---|
| DRAFT | INTAKING |
| RECEIVED | SUBMITTED / TRIAGING / PENDING_REVIEW / ANALYSIS_FAILED, 공개 회신 없음 |
| REPLIED | 공개 회신 존재 |
| CLOSED | CLOSED |
| CANCELED | CANCELED |
| EXPIRED | EXPIRED |

**POST `P/requests/{rid}/items/{iid}/decisions` 요청** (L1218)
| 필드 | 형식·제약 | 근거 |
|---|---|---|
| baseline_id | 현재 확정(CONFIRMED) 기준선 | L1114 |
| verdict | `IN_SCOPE / OUT_OF_SCOPE / NEEDS_CLARIFICATION` | L285, L739 |
| reason | 비어 있지 않은 텍스트 | L740 |
| evidence_item_ids | 배열, 해당 기준선에 있는 항목 ID만 | L741, L1114 |
| revision_units | 0 또는 1, IN_SCOPE 아니면 0 | L742, L748 |
| expected_version | 항목 row_version | L725, L1218 |

응답 201 + ledger 잔여량 (L1218).

**Owner DTO**: 원문·첨부·AI/최종 판정·근거·버전 및 Issue 상태 제공. secret/token 원문/OTP/저장소 서명 URL은 전용 엔드포인트에서만 (L1305). AI 결과에서 하위 항목의 내부 근거를 DTO로 직접 전달하지 않는다 (L1230).

### 3.3 비즈니스 규칙
1. 접수는 텍스트 필수(이미지 없이 텍스트만 가능), 이미지는 선택 (L282). 첨부 업로드 → `docs/60_files_jobs_webhook.md` §3.
2. 접수 시작 응답은 201 및 질문 작업 상태; AI는 별도 outbox (L282). AI 장애/한도 초과도 접수 차단 금지 (L283, L1338).
3. 질문 대기 중에도 '바로 전달'(skip) 가능. timeout 15초 UX 이후 고정 질문 또는 skip; 이미 접수된 경우 늦은 AI 출력 폐기 (L283). 질문 문구는 서버가 승인된 템플릿으로 렌더링 → `docs/70_ai_pipeline.md` §3.
4. receipt·grant의 정의·수명·검증(매 조회 hash 비교, 회전 시 grant 무효, 분실 시 재발급, 취소/만료 후 무효, 링크 소지자 안내) → `docs/10_auth_tenant.md` §3 R6 (L193).
5. intake는 원문·receipt·최초 session grant를 한 트랜잭션에 저장하고 응답에 `receipt_url`을 1회 포함한다 (L282, L1257). 새로고침 복구는 grant 기반 (L283).
6. claim은 body의 receipt secret과 scope 일치를 확인한 뒤 현재 portal session에 `request_grants` 행을 저장한다 (L1258). Owner `rotate-receipt`는 기존 receipt 폐기 후 새 조회 링크를 1회 표시하고 audit 기록 (L1215).
7. 멱등 결과에 비밀 반환이 필요한 경우 암호화된 단기 결과 보관 또는 최초 응답 유실 시 기존 session grant로 receipt 재발급(이전 receipt 폐기) (L1123) → 저장 방식 `docs/00_common.md` §4.
8. 요청별 원문·첨부는 다른 Visitor에게 노출 금지 (L283). 첨부 열람·다운로드는 Owner만 (L176, L1230).
9. 분석 입력: 확정 baseline 버전, 승인된 계약 항목 및 제외 규칙, 수정 잔여량, 원문/추가 답변(마스킹) (L284). AI 제안 항목 최대 10개, 원문 위치/요구·긴급도·기한 유지 (L284).
10. 분석 실패 시 원문 기반 수동 항목 1개 이상 작성 가능. Owner가 분리/병합/수정하고 항목별 최종 판정 (L284).
11. 감정 순화 결과는 TRIAGE `public_summary`(고객용)와 항목 `summary`(내부)로 저장·표시, 감정 점수 필드 없음. 내부 분석 결과는 공개 회신에 자동 복사 금지 (L284).
12. 각 요청 분석/최종 판정은 사용한 baseline version과 근거 항목 ID를 고정. 신규 변경 합의 전 AI OUT_OF_SCOPE는 추가 협의 제안일 뿐 계약 변경 아님 (L239).
13. 최초 확정 이후 AI 재실행이 Owner 결정을 덮을 수 없다 (L285). 계약서와 다른 규칙은 baseline에 명시 (L285).
14. 회신은 Owner만 발행, 수정/추가 협의는 append-only 기록. 클라이언트 추가 의견은 새 요청으로 접수(채팅 미지원) (L286). 회신 발행은 동일 item의 최신 판정 참조, 과거 회신은 수정 없이 추가 기록 (L1230). OUT_OF_SCOPE는 일정/견적 협의 안내까지, 비용·계약 변경 자동 확정 없음 (L286).
15. Issue 생성은 DECIDED 항목에서 Owner가 텍스트 미리보기/확인 후 수행. IN_SCOPE만 기본 허용(OUT_OF_SCOPE는 합의된 새 기준선으로 재판정 후 생성) (L287). Owner가 승인한 텍스트만 외부 전송 (L223).
16. 전송 전 project/repo/권한·최신 decision 확인 (L287). 워커는 GitHub write 직전 프로젝트/연동 상태를 재검증하고 CONNECTED일 때만 쓰기 (L234).
17. UNKNOWN 대사: 대상 repo Issue 목록 및 marker 조회 → 1건이면 연결, 0건이라도 원격 미반영이 확실하지 않으면 수동 확인, 2건 이상 운영자 경보 (L287). 대사에서 본문 조회 예외는 marker 문자열 존재 여부 판정에 국한, 본문 전체/다른 필드 저장·로그·LLM 전송 금지 (L1230).
18. 기존 이슈에 연결하는 수동 대사는 Owner의 명시 검증 필요 (L287). 회신 발행은 별개 API/작업이며 Issue 실패로 회신을 롤백하지 않는다 (L287).
19. 작업 중인 항목의 판정 정정/종료 금지 (TX08 L1115).
20. 모든 항목 CLOSED 및 미완료 외부 작업 없음 → parent CLOSED. CLOSED는 보존기간 내 고객 조회 가능, 추가 요청은 새 receipt. 고객은 원문 편집/삭제 불가, 개인정보 요청 절차 제공 (L288).
21. 프로젝트 상태: ACTIVE만 신규 요청 가능; PAUSED는 기존 요청 조회, Owner 기존 회신/철회만 (L200). INTAKING 시작과 ACTIVE 쓰기 한도는 서버 검증 (L1247). COMPLETED/ARCHIVED는 기존 요청 조회만 (L1247).
22. 집중 중에도 접수 가능. 미확인 수는 SUBMITTED 이후 `seen_at IS NULL` 카운트, Owner 상세 열람 시 seen (L248).

## §4 화면

공통 UI·디자인 토큰·문구 원칙 → `docs/80_ui_common.md`.

| 화면 / 경로 | 대상 | API 매핑 | 필수 UX 상태 | 근거 |
|---|---|---|---|---|
| `/app/projects/{pid}/requests` | Owner | requests, mark-seen, items, decisions, messages, issue-operation | 원문 접힘(긴급도/기한은 노출), 항목 분리·근거·잔여 수정, 회신/Issue 독립, UNKNOWN 안내 | L1369 |
| `/p/{public_id}/request/new` | Visitor | assets, requests/intake, submit | 텍스트 필수/첨부 제한, 질문 대기/건너뛰기, 접수 완료, 조회 링크 보관 안내 | L1373 |
| `/p/{public_id}/requests/{rid}` | Requester | claim, GET request | 조회권 없음/분실 안내, 공식 회신, 민감 정보 공유 경고 | L1374 |

문구 규칙
- 요청 화면: '정확한 전달을 위해 한 가지만 확인해 주세요.' 또는 '바로 전달하기'. AI가 비용·거절을 직접 판정하지 않는다 (L1395).
- 오류는 원인과 가능한 조치를 안내; 'AI 실패'만 표시하고 접수 차단 금지. 고객에게 내부 AI 분석 비노출 (L1397).
- receipt 링크 표시 시 링크 소지자 조회 가능 안내 필수 → 규칙 `docs/10_auth_tenant.md` §3 R6 (L193).
- 고객 화면에서 AI 스코프 제안을 직접 발행하지 않는다 (L1324).

## §5 검증 기대값

### T10 — 접수·질문·receipt (PRD L1470)
1. INTAKE 결과 질문 0개, 1개, 2개 각각에서 `Q/requests/intake` 201 후 GET `Q/requests/{rid}`는 공개 status `DRAFT`를 반환하고, `intake_questions` 배열 길이는 2 이하 (L681, L1305).
2. 질문 대기 중 `submit` action=SKIP → 200 {status:SUBMITTED}, `answer` NULL, `submitted_at` 설정, 분석 작업 1건 생성 (L283, L1260).
3. AI 장애(공급자 503·한도 초과) 상태에서도 intake 201, submit 200으로 SUBMITTED 도달 (L283, L1338).
4. 동일 Idempotency-Key·동일 payload로 submit 2회 → 두 응답 동일, 분석 작업 1건만 존재. 이미 SUBMITTED인 요청에 다시 submit → 동일 결과 (L212, L283).
5. 새로고침(같은 portal session) 후 GET `Q/requests/{rid}` → grant로 조회 성공 (L283).
6. 접수 시작 후 24h 경과한 INTAKING 요청 → EXPIRED; 이후 submit → 410 INTAKE_EXPIRED, receipt 무효 (L193, L283, L1144).
7. cancel 후 상태 CANCELED, 공개 status `CANCELED`, receipt 무효; SUBMITTED 요청 cancel 거부 (L193, L1261).
8. receipt 분실: Owner `rotate-receipt` 후 이전 receipt로 claim → 실패(일반 오류), 새 receipt로 claim → 200, audit 기록 1건 (L193, L1215).
9. 다른 브라우저: 새 portal session exchange 후 receipt claim → 200, 이후 조회 성공. 포털 토큰 회전 후 기존 session grant로 조회 → 거부, 신규 세션에서 receipt 재교환 → 성공 (L193).
10. 다른 사람 요청: 요청 A의 grant만 가진 session으로 요청 B GET → 거부; grant 없는 session으로 GET → 거부. 응답에 원문·첨부·내부 판정·GitHub 링크 필드 없음(허용 필드 정확 집합 검사) (L193, L283, L1305).
11. SUBMITTED 이후 `raw_message`·`answer`·`requester_name` UPDATE 시 DB 예외 'submitted request content is frozen' (L1090~L1099).

### T11 — 항목·판정·원장 (PRD L1471)
1. 혼합 요청(버그 1 + 신규 기능 1) TRIAGE 성공 시 `request_items` 2건 이상 생성, 각 항목에 독립 판정·근거·회신 가능 (L284~L286).
2. TRIAGE 실패 → ANALYSIS_FAILED; Owner가 `items` POST로 수동 항목 작성 후 PENDING_REVIEW 진행, 판정·회신 가능 (L284, L297).
3. 판정 `evidence_item_ids`에 선택 기준선에 없는 ID 포함 → 거부; 현재 확정이 아닌 baseline_id → 거부 (L1114).
4. OUT_OF_SCOPE 또는 NEEDS_CLARIFICATION에 revision_units=1 → DB CHECK 위반으로 거부 (L748).
5. 판정 정정: revision 1(units=1) → revision 2(units=0) 생성 시 ledger delta −1 기록, 합계 0으로 복귀; `scope_decisions` 기존 행 UPDATE/DELETE는 DB 예외 (L285, L1008~L1010, L1114).
6. 잔여 수정 한도 1, 동시에 두 항목에 units=1 판정 요청 → 한 건만 성공, ledger 합계 1 초과 없음, 음수 없음 (L285, L1114).
7. Owner 판정 이후 `retry-analysis` → 확정 항목의 판정·요약 변경 없음(미확정 항목만 대상) (L285, L1214).
8. 회신 발행 후 공개 DTO `replies[]`에 1건 추가, 공개 status `REPLIED`; 회신 정정은 새 message로 추가되고 기존 행 불변 (L286, L1230, L1305).
9. 공개 DTO에 판정 사유·verdict·비용·AI 제안 필드 없음 (L286, L1305).

### T12 — Issue 작업 (PRD L1472)
1. 같은 항목에 issue-operation POST 동시 2회 → `issue_operations` 1행(`item_id UNIQUE`), 외부 Issue 생성 호출 1회 이하 (L771, L1115).
2. SUCCEEDED 이후 동일 POST → 동일 `github_issue_number`/URL 반환, 추가 생성 없음 (L287, L1220).
3. 성공 응답 유실(타임아웃) → UNKNOWN, 자동 재호출 없음; issue-operation POST 재시도는 409 ISSUE_UNKNOWN (L162, L287, L1143).
4. reconcile: marker 일치 Issue 1건 → SUCCEEDED로 연결; 0건 → 자동 재생성 없이 수동 확인 대기; 2건 이상 → 운영자 경보, 자동 생성 없음 (L287).
5. resolve: Owner가 원격 번호 제출 → 서버 원격 검증 후 연결(200) 또는 확인 근거 후 재시도(202) (L1223).
6. 회신 독립: Issue FAILED/UNKNOWN 상태에서도 messages POST 성공, 회신은 롤백되지 않음 (L287).
7. 부분 실패 재시도: FAILED → QUEUED 재시도 시 같은 operation 행 사용, 성공 시 SUCCEEDED (L207).
8. Issue 작업 진행 중(QUEUED/RUNNING/UNKNOWN) 항목에 판정 정정·close → 거부 (L1115).
9. CONNECTED가 아닌 연결 상태에서 worker는 GitHub write를 수행하지 않는다 (L234).

## §6 미결·PRD 불명확

| ID | 내용 | 근거 |
|---|---|---|
| U-01 | PRD L285 vs L754 vs L1114: §5.3은 ledger "delta +1/-1"이라 하나 DDL은 `delta IN (-1,0,1)`이고 TX07은 "delta=새 units−직전 units"(0 가능). 변화 없는 정정(0→0, 1→1)에 delta 0 행을 기록할지 행을 생략할지 미정(PRD 근거 없음). → OI-005 | L285, L754, L1114 |
| U-02 | PRD L1216 vs L721: 항목 생성 API 입력은 `due_text`, DDL 컬럼은 `requested_due_text`(TRIAGE 출력은 `due_text` L1322). API 필드명 확정 필요. → OI-082 | L721, L1216, L1322 |
| U-03 | `intake_question_status`(PENDING/READY/SKIPPED/FAILED)의 전이 조건과 intake 응답 `question_status` 값과의 대응이 미정(PRD 근거 없음). 15초 timeout 후 "고정 질문" 사용 시 상태 값도 미정. → OI-083 | L282~L283, L682, L1257 |
| U-04 | 공개 요청 DTO 예시(L1297~L1303)에 접수 질문 필드가 없으나 L1259는 "접수 질문" 포함. 질문 필드명·형식 미정. `summary`가 `public_summary`와 같은지, `public_summary` NULL(분석 전/실패) 시 표시값 미정("원문 기반 기본 접수 상태만 반환" L1324의 구체 형식 없음). → OI-084 | L683, L1259, L1297~L1303, L1324 |
| U-05 | 공개 status 매핑에서 회신이 있는 상태로 CLOSED된 경우 `REPLIED`와 `CLOSED`의 우선순위 미정. → OI-085 | L1305 |
| U-06 | 다음 실패의 HTTP·오류 코드가 PRD에 없음: 비ACTIVE 프로젝트 intake, OPEN 아닌 항목 PATCH/DELETE, ledger 한도 초과·비확정 baseline 판정, item/request close 조건 미충족, Issue 생성 대상 verdict 위반. §7.1 공통 코드(STATE_CONFLICT 등) 적용 여부 결정 필요. → OI-001, OI-027 | L1143, L1217~L1225, L1247 |
| U-07 | claim 요청 body의 receipt secret 필드명 미정("body secret"만 명시). → OI-086 | L1258 |
| U-08 | `request_messages`에 발행 여부/발행 시각 컬럼이 없음. "확인하고 발행"(L286)·"명시 발행"(L1219)과 공개 DTO `published_at`(L1301)이 행 생성=발행이며 `created_at`을 쓰는 것인지 미정. → OI-087 | L286, L758~L767, L1219, L1301 |
| U-09 | TRIAGE 출력의 `verdict`, `evidence_item_ids`, `reason`, `effort_hint`, `reply_accept`, `reply_out_of_scope` 저장 위치가 명시되지 않음(`request_items.ai_proposal` jsonb로 추정되나 PRD 근거 없음). `client_requests`에 AI 분석 상태 컬럼이 없어 Owner GET의 "AI 상태"(L1212) 산출 기준 미정. → OI-013 | L723, L1212, L1322 |
| U-10 | SUBMITTED→TRIAGING 전이 시점(작업 claim 시점 등), ANALYSIS_FAILED→PENDING_REVIEW 전이 트리거(수동 항목 생성 시 자동 전이 여부) 미정. → OI-088 | L205, L284, L297 |
| U-11 | `retry-analysis`가 기존 OPEN AI 항목을 교체하는지 추가하는지 미정("미확정 항목만"만 명시). → OI-089 | L1214 |
| U-12 | 24h 미제출 EXPIRED 전이 수행 주체(스케줄 작업/조회 시 판정)와 취소·만료 시 `receipt_revoked_at` 설정 여부 미정. → OI-090 | L193, L283, L685 |
| U-13 | 요청 CLOSED가 자동 전이(L288 "→ parent CLOSED")인지 Owner 명시 호출(L1225 POST close)인지 불명확. → OI-091 | L288, L1225 |
| U-14 | Issue 생성 "IN_SCOPE만 기본 허용"의 "기본" 예외 범위, NEEDS_CLARIFICATION 항목의 Issue 생성 가능 여부 미정. → OI-014 | L287 |
| U-15 | marker 문자열 정확한 형식(`quietbridge-operation:` 뒤 값이 operation UUID인지), resolve 입력 필드명, "2건 이상 운영자 경보" 수단 미정. → OI-086 | L287, L1223 |
| U-16 | `issue_operations`에 lease 컬럼이 없음. TX08 "lease fencing"은 `jobs`의 lease_token으로 수행한다고 읽히나 명시 없음 → `docs/60_files_jobs_webhook.md` 참조 필요. → OI-092 | L768~L784, L1115 |
| U-17 | Owner 수동 접수(POST `P/requests`) 201 응답에 receipt URL을 포함하는지 미정("receipt 직접 전달 가능"만 명시). → OI-093 | L282, L1211 |
| U-18 | PAUSED 프로젝트에서 Owner 판정·Issue 생성·항목 close 허용 여부 미정(L200은 "Owner 기존 회신/철회만"). → OI-015 | L200 |
| U-19 | 프로젝트 종료(TX14) 시 INTAKING 요청을 취소/만료 처리하는지 등 "정리" 방식 미정. → OI-094 | L200, L1121 |
| U-20 | 반영 확인: D01(무로그인 접수·요청별 비밀 조회권)은 L193·L282·L1257~L1258에, D04(항목별 최종 판정·수정 사용 원장)는 L285·L733~L757에 반영됨. §13 SCOPE-02~08 반영 위치(§5.3, §6.2, §7.4)와 일치. SCOPE-03의 `ai_analysis_json`은 v2 DDL에 존재하지 않으며 항목 `ai_proposal`로 대체된 것으로 확인. | L19, L22, L1535, L1557~L1562 |
