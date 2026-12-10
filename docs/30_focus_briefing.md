# 집중 모드·응답 슬롯·브리핑 (30)

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §0(L27 D09, L23 D05), §2.2(L74), §4.3(L200, L203~204), §5.2(L243~276), §6.2(L494~514, L602~652, L1041, L1089), §6.3(L1111~1112, L1123), §7.3(L1187~1204), §7.6(L1254~1255), §7.8(L1293), §9.1(L1367~1368, L1372), §9.3(L1394), §11.1(L1468~1469), §13(FOCUS-01~03, BRIEF-01~02, BRIEF-04, UX-02)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 PRD 절
- §5.2 전체: 프로젝트 단위 집중 모드, 정기 확인(응답) 슬롯, 단일 휴무 기간·예외 공지, `next_check_at` 우선순위, 브리핑 기간·cutoff·스케줄러·발행·watermark·정정·철회·카톡 공유 (PRD §5.2 L243~276)
- §4.3 Focus·Briefing 상태 전이 (L203~204), §7.3 전체, §7.6 `GET Q/briefings`·`GET Q/briefings/{bid}`

### 1.2 모듈 경계 (참조만)
- `projects` 테이블의 `briefing_days`, `briefing_hour_kst`, `response_notice`, `away_starts_at`, `away_ends_at` 컬럼 DDL과 이를 바꾸는 `PATCH P` → `docs/20_github_project_baseline.md` §2·§3. 이 문서는 해당 값의 **의미·계산 규칙**을 정한다.
- 포털 홈 `GET Q`·DTO(focus, next_check_at 필드 포함) → `docs/20_github_project_baseline.md` §3. 이 문서는 그 값의 계산 규칙을 제공한다.
- BRIEFING AI 파이프라인 입력·출력 스키마·한도·`ai_runs` → `docs/70_ai_pipeline.md` (PRD §8.2 L1320)
- 스케줄러 job claim·lease·재시도, `GET P/jobs/{jid}` → `docs/60_files_jobs_webhook.md`
- 포털 링크 원문 복호화(KMS)·회전 → `docs/10_auth_tenant.md`
- 미확인 요청 수(`seen_at`) → `docs/40_request_scope.md`
- 공개 정책(`client_visible`, `public_at_confirmation`)·`github_item_events` → `docs/20_github_project_baseline.md` §3.3
- TX04·TX05 원문 → `docs/02_db_core.md` §6

### 1.3 용어
| 용어 | 정의 | 근거 |
|---|---|---|
| 집중 세션 활성 | 현재 시각이 `[starts_at, ends_at)`이고 조기 종료(`ended_early_at`) 없음 | L203 |
| 정기 확인 슬롯 | (ISO 요일 1~7, KST 분 단위 시각), 프로젝트당 최대 14개 | L248 |
| 휴무 기간 | 프로젝트당 단일 기간(`away_starts_at`~`away_ends_at`, 양 끝 경계 포함 여부는 PRD 미정), 둘 다 NULL 또는 둘 다 값 | L248, L458 |
| watermark | 다음 일반 브리핑의 `period_start`가 되는 값 = 마지막 **정정이 아닌** PUBLISHED 브리핑의 `period_end`(최초는 최초 baseline 확정 시각) | L252 |
| cutoff | 초안 수집 종료 시각 = `period_end` | L252 |
| 정정 브리핑 | `correction_of`로 원본을 참조하는 별도 브리핑, watermark 불변 | L254 |

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`response_slots` (PRD L494~500)

```sql
CREATE TABLE response_slots (
  project_id uuid NOT NULL REFERENCES projects(id),
  iso_weekday smallint NOT NULL CHECK (iso_weekday BETWEEN 1 AND 7),
  local_time time NOT NULL,
  PRIMARY KEY (project_id,iso_weekday,local_time),
  CHECK (extract(second FROM local_time)=0 AND local_time<'24:00'::time)
);
```

`focus_sessions` 및 인덱스 (PRD L501~514)

```sql
CREATE TABLE focus_sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  created_by uuid NOT NULL REFERENCES users(id),
  label nonempty_text NOT NULL CHECK (length(label)<=140),
  starts_at timestamptz NOT NULL DEFAULT now(),
  ends_at timestamptz NOT NULL,
  next_reply_at timestamptz NOT NULL,
  ended_early_at timestamptz,
  CHECK (ends_at>starts_at AND ends_at<=starts_at+interval '24 hours'),
  CHECK (next_reply_at>=starts_at),
  CHECK (ended_early_at IS NULL OR ended_early_at>=starts_at)
);
CREATE INDEX ix_focus_active ON focus_sessions(project_id,ends_at) WHERE ended_early_at IS NULL;
```

`briefings` 및 인덱스 (PRD L602~624)

```sql
CREATE TABLE briefings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  period_start timestamptz NOT NULL,
  period_end timestamptz NOT NULL,
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PUBLISHED','DISCARDED')),
  revision integer NOT NULL DEFAULT 1 CHECK (revision>0),
  title text NOT NULL DEFAULT '',
  body_md text NOT NULL DEFAULT '',
  share_text text NOT NULL DEFAULT '', -- 링크 비밀 제외
  staging_url_snapshot text,
  published_by uuid REFERENCES users(id),
  published_at timestamptz,
  correction_of uuid,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id), FOREIGN KEY(project_id,correction_of) REFERENCES briefings(project_id,id),
  CHECK(period_end>=period_start),
  CHECK ((status='PUBLISHED' AND published_by IS NOT NULL AND published_at IS NOT NULL)
    OR (status<>'PUBLISHED' AND published_by IS NULL AND published_at IS NULL))
);
CREATE UNIQUE INDEX uq_open_briefing ON briefings(project_id) WHERE status='DRAFT';
CREATE INDEX ix_briefing_public ON briefings(project_id,published_at DESC) WHERE status='PUBLISHED';
```

`briefing_sources` (PRD L625~636)

```sql
CREATE TABLE briefing_sources (
  project_id uuid NOT NULL,
  briefing_id uuid NOT NULL,
  item_id uuid NOT NULL,
  item_version bigint NOT NULL,
  event_id uuid, -- 기간 중 관측 변경이 있는 경우; 현재 상태 source는 NULL
  public_snapshot jsonb NOT NULL CHECK(jsonb_typeof(public_snapshot)='object'),
  PRIMARY KEY(briefing_id,item_id,item_version),
  FOREIGN KEY(project_id,briefing_id) REFERENCES briefings(project_id,id),
  FOREIGN KEY(project_id,item_id) REFERENCES github_items(project_id,id),
  FOREIGN KEY(project_id,event_id) REFERENCES github_item_events(project_id,id)
);
```

`briefing_withdrawals` (PRD L637~644)

```sql
CREATE TABLE briefing_withdrawals (
  project_id uuid NOT NULL,
  briefing_id uuid PRIMARY KEY,
  actor_id uuid NOT NULL REFERENCES users(id),
  reason nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,briefing_id) REFERENCES briefings(project_id,id)
);
```

`briefing_share_events` (PRD L645~652)

```sql
CREATE TABLE briefing_share_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  briefing_id uuid NOT NULL,
  actor_id uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,briefing_id) REFERENCES briefings(project_id,id)
);
```

소유 테이블에 딸린 트리거 (PRD L1041, L1089)

```sql
CREATE TRIGGER protect_briefing BEFORE UPDATE OR DELETE ON briefings FOR EACH ROW EXECUTE FUNCTION protect_frozen_record();
CREATE TRIGGER protect_briefing_sources BEFORE INSERT OR UPDATE OR DELETE ON briefing_sources FOR EACH ROW EXECUTE FUNCTION protect_frozen_child();
```

- `touch_updated_at` 트리거(briefings)와 `immutable_row` 트리거(briefing_withdrawals, briefing_share_events)는 DO 블록으로 일괄 생성 (L991~996, L1007~1012). 함수·DO 블록 원문 → `docs/02_db_core.md` §4
- 효과: `briefings`는 `status<>'DRAFT'`(PUBLISHED·DISCARDED)이면 UPDATE/DELETE 거부(L1032), `briefing_sources`는 부모 briefing이 DRAFT일 때만 INSERT/UPDATE/DELETE(L1077~1084), `briefing_withdrawals`·`briefing_share_events`는 UPDATE/DELETE 거부(append-only, L1008~1010). `qb_retention`만 보존 만료 DELETE 가능.

### 2.2 Focus 상태 (PRD §4.3 L203, §5.2 L247)

| 상태 | 조건 | 전이 원인 | 근거 |
|---|---|---|---|
| 활성 | now ∈ `[starts_at, ends_at)` 이고 `ended_early_at IS NULL` | POST `P/focus` | L203, L247 |
| 만료 | now ≥ `ends_at` | 시간 경과(현재 시각 계산, job 비의존) | L203, L247 |
| 조기 종료 | `ended_early_at` 설정 | POST `P/focus/stop`(멱등), 또는 새 세션 시작 시 이전 미종료 세션 종료 | L203, L247 |

- 만료/stop 후 표시 제거; 새 시작 시 기존 종료 (L203).

### 2.3 Briefing 상태 전이 (PRD §4.3 L204, §5.2 L252~254)

| 현재 | 다음 | API/원인 | 조건 | 근거 |
|---|---|---|---|---|
| (없음) | DRAFT | 스케줄러 또는 POST `P/briefings/generate-draft` | 프로젝트당 DRAFT 최대 1개(`uq_open_briefing`) | L252, L623, L1195 |
| DRAFT | DRAFT(revision+1) | generate-draft mode=regenerate | cutoff 확장·revision 증가 | L252 |
| DRAFT | PUBLISHED | POST `P/briefings/{bid}/publish` | expected_revision, 공개 필터/입력 revision 재검증 | L253, L1198 |
| DRAFT | DISCARDED | POST `P/briefings/{bid}/discard` | watermark 유지 | L204, L252, L1199 |
| PUBLISHED | (철회 기록) | POST `P/briefings/{bid}/withdraw` | 상태 불변, `briefing_withdrawals` append | L204, L254, L1200 |

- 공개본 수정/삭제 금지; 정정은 별도 발행(L204).

### 2.4 관련 트랜잭션 → `docs/02_db_core.md` §6
- TX04 집중 설정: project lock; 슬롯 최대 14, (요일, 시각) 중복 거부; briefing_days 중복 거부; 휴무·다음 확인 시각 계산은 §5.2; 집중 세션 활성 확인 및 이전 종료 (L1111)
- TX05 브리핑: project lock→briefing row; 일반 브리핑 period monotonic, 열린 초안 제약, source/current visibility, event_id와 item/version 일치, expected revision 검증; frozen 내용 생성; 일반/수동 발행 watermark 전진·정정 불변 (L1112)

## §3 API

공통: base `/api/v1`, `P`=`/app/projects/{pid}`, `Q`=`/portal/{public_id}`. 시간 입력 오프셋 필수(없으면 422), 출력 `+09:00`, mutating 요청 `Idempotency-Key`·CSRF·Origin, 비동기 202, 공통 오류 → `docs/00_common.md` §5·§6 (L1129~1148). 쓰기 가능 상태: 발행·집중은 ACTIVE만, PAUSED는 Owner 기존 철회만 (L200).

### 3.1 엔드포인트 표

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| GET | `/app/projects/{pid}/response-slots` | Owner | — | 슬롯 목록 KST `[{iso_weekday,time}]` (L1191) | 200 | 공통 |
| PUT | `/app/projects/{pid}/response-slots` | Owner | KST `[{iso_weekday,time}]` 0~14개 | 전체 교체; 15개 이상·(요일,시각) 중복 거부(TX04) (L1191, L1111) | 200 | 중복/초과 거부, 코드 미정(OI-026) |
| GET | `/app/projects/{pid}/focus` | Owner | — | 현재 활성 session 또는 null, `next_check_at`(§3.2 규칙) (L1192) | 200 | 공통 |
| POST | `/app/projects/{pid}/focus` | Owner | label, ends_at, next_reply_at | ACTIVE만; project row lock으로 이전 미종료 세션 종료 후 새 세션 생성(TX04) (L247, L1193) | 201 | 입력 검증 실패(label 1~140, ends_at>starts_at, ≤24h, next_reply_at≥starts_at, 오프셋 없음) 거부: 400/422 구분 미정(OI-026) (L247, L1139, L1146) |
| POST | `/app/projects/{pid}/focus/stop` | Owner | — | 조기 종료, 멱등 (L247, L1194) | 204 | 공통 |
| POST | `/app/projects/{pid}/briefings/generate-draft` | Owner | mode=scheduled/manual/regenerate, correction_of? | cutoff 서버 산출; source 고정 후 commit, AI는 commit 이후; AI 한도/장애 시 빈 편집 가능 draft (L252, L1195, L1204) | 202 | 열린 초안이 있을 때 수동·정정 생성 409(코드 미정, OI-027) (L252, L1195) |
| GET | `/app/projects/{pid}/briefings` | Owner | 상태, 페이지 | 목록(철회 기록 포함) (L1196) | 200 | 공통 |
| GET | `/app/projects/{pid}/briefings/{bid}` | Owner | — | 브리핑 상세 (L1197) | 200 | 공통 |
| PATCH | `/app/projects/{pid}/briefings/{bid}` | Owner | title, body_md, share_text, staging_url_snapshot, expected_revision | DRAFT만 편집 (L1197, L253) | 200 | revision 불일치 409 `VERSION_CONFLICT`(L1143); 비DRAFT 변경은 트리거 거부(L1032) |
| POST | `/app/projects/{pid}/briefings/{bid}/publish` | Owner | expected_revision, 최종 공개 문구 확인 | ACTIVE만; 공개 필터/입력 revision 재검증, 내용 동결, 일반/수동 발행 watermark 전진·정정 불변(TX05) (L253~254, L1198) | 200 | 409 `VERSION_CONFLICT`; 숨김·sync 변경 자료 존재 시 재검토/재생성 요구(코드 미정, OI-001) (L253) |
| POST | `/app/projects/{pid}/briefings/{bid}/discard` | Owner | — | DRAFT → DISCARDED, watermark 유지 (L252, L1199) | 204 | 공통 |
| POST | `/app/projects/{pid}/briefings/{bid}/withdraw` | Owner | 사유(reason) | PUBLISHED 공개 철회, `briefing_withdrawals` append, 공개 목록/공유 차단 (L254, L1200) | 200 | 공통 |
| POST | `/app/projects/{pid}/briefings/{bid}/copy-share` | Owner | — | 발행 상태·철회 확인, 발행된 share_text에 **현재** 포털 링크 삽입(링크 저장 안 함) (L254, L1201) | 200 `{text}` | 미발행·철회 시 거부(코드 미정, OI-001) |
| POST | `/app/projects/{pid}/briefings/{bid}/mark-shared` | Owner | — | 수동 전송 확인 이벤트 `briefing_share_events` insert (L254, L1202) | 201 | 공통 |
| GET | `/portal/{public_id}/briefings` | Visitor(portal session) | 페이지 | PUBLISHED, 미철회만 (L1254) | 200 | 401 `SESSION_REQUIRED`/`SESSION_EXPIRED` (L1140) |
| GET | `/portal/{public_id}/briefings/{bid}` | Visitor(portal session) | — | 공개 발행본만 (L1255) | 200 | 404 `NOT_FOUND`(비공개·타 프로젝트, L1142) |

### 3.2 집중 모드·슬롯·휴무·next_check_at 규칙 (PRD §5.2 L247~248)

- 집중 입력: 고객용 라벨 1~140자, 종료 예정(`ends_at`), 다음 확인 예정(`next_reply_at`, 미래 시각). `ends_at > starts_at`, `next_reply_at >= starts_at`, 최대 24h (L247, L505~511).
- 현재 시각 기반 계산; 프로젝트 row lock으로 이전 미종료 세션 종료 후 새 세션 생성. stop 멱등. 만료는 job에 의존하지 않음 (L247).
- 슬롯: ISO 요일 1~7, KST 분 단위 시각(초=0), 프로젝트당 최대 14개 (L248, L496~499). 휴일 달력 자동 적용 없음 (L248).
- 휴무: Owner가 단일 휴무 기간과 예외 공지(`response_notice`, ≤200자)를 수동 설정. 휴무 기간 내 정기 슬롯은 다음 확인 시각 계산에서 제외하고 포털에 공지 표시 (L248, L446).
- `next_check_at` 우선순위 (L248):
  1. 집중 활성 중이면 `focus.next_reply_at`
  2. 아니면 휴무 기간을 제외한 다음 정기 슬롯(KST 기준)
  3. 둘 다 없으면 `null` 및 '확인 예정 시간 미설정'
- 집중 중 `next_reply_at` 경과 시 '예정 시간이 지났습니다. 순차 확인 중' 표시; 확정 답변 시각처럼 보이지 않게 표현 (L248, L1394).
- 집중 중에도 접수 가능; 미확인 수는 SUBMITTED 이후 `seen_at IS NULL` 카운트(→ `docs/40_request_scope.md`). 이메일/푸시 보류 큐 없음. 작업이 집중 종료 시 사라지지 않음 (L248, D09 L27).
- 집중은 프로젝트 단위만(워크스페이스 전체 집중은 v3) (L82, §13 FOCUS-01 L1563).

### 3.3 브리핑 기간·스케줄러 규칙 (PRD §5.2 L252)

- 발행 예정: 프로젝트별 ISO 요일(`briefing_days`, 기본 `{2,4}`)·KST 0~23시(`briefing_hour_kst`, 기본 16) (L252, L444~445).
- 초안 스케줄: 예정 1h 전(00시 예정은 전날 23시). 스케줄러 매분 실행, job key `briefing:{project_id}:{scheduled_at_utc}`.
- 놓친 예정 시간은 다음 실행 때 최근 1회만 보충; 여러 미발행 기간은 하나의 열린 초안으로 합침. 프로젝트당 DRAFT 최대 1개.
- 열린 초안이 있으면 수동 공지·정정 브리핑 생성은 409 거부 및 "기존 초안을 발행 또는 폐기" 안내.
- 기간: `period_start` = 마지막 정정이 아닌 PUBLISHED의 `period_end`(최초는 최초 baseline 확정 시각), `period_end` = cutoff. 대상은 `[start, end)`의 관측 이벤트 + 현재 공개 진행 중 항목(구분 저장). 시간 범위와 관측 변경 ID 저장(`briefing_sources`).
- 직렬화: 관측 이벤트 insert와 cutoff 확정은 동일 project lock 획득; `observed_at`은 lock 획득 후 DB `clock_timestamp()`.
- 생성 순서: [start,end) 대상 source를 먼저 고정 → commit → AI 호출. DB 잠금으로 동시 초안 생성/발행 방지.
- 발행 지연 중 추가 이벤트는 다음 기간 대상. 재생성 시 cutoff 확장·revision 증가.
- watermark: 일반 브리핑 발행 성공 때만 전진(정정 제외). 수동 공지(`mode=manual`)는 일반 기간 규칙 적용, 발행 시 전진. 폐기 시 유지. 되돌리지 않음 (L252, L254).
- 빈 기간: '변경 없음'으로 기록, 무의미한 자동 AI 호출 없음; Owner는 수동 공지 발행 가능 (L252).

### 3.4 초안 내용·발행·공유·정정·철회 규칙 (PRD §5.2 L253~254, §7.3 L1204)

- 초안 입력: 공개 고객용 제목/허용된 상태 변화·Owner가 쓴 공개 다음 계획만. 완료 후보는 `closed completed` 이슈만; PR merge는 근거일 뿐 완료/배포 보장 아님; 재오픈은 진행 중; 미병합 PR 완료 제외. 근거 없는 배포·개발률·날짜·약속 금지 (L253). 스키마·검증 → `docs/70_ai_pipeline.md`.
- 초안 편집 가능, 공개 입력 항목 ID 및 revision 기록. 발행 시 공개 필터/입력 revision 재검증; 이미 숨김 처리되거나 sync 정보가 바뀐 자료는 재검토/재생성 요구 (L253).
- 수동 fallback: AI 한도/장애 시 허용된 source 기반 빈 편집 가능 draft; Owner가 본문·공유 문구 작성 후 publish. 초안 생성 상태는 job API로 확인 (L1204).
- PUBLISHED 내용·공유 문구는 해당 시점 고정(버전, Owner, 공개 근거, 공개 스테이징 URL, 승인 문구) (L254).
- 카톡 공유: 공유 텍스트는 발행 본문/검토된 공개 요약에서 생성·Owner 확인. 포털 링크는 저장하지 않고 복사 시 현재 링크 삽입(회전 후 새 링크). 비밀을 LLM·브리핑 DB에 보내지 않음(`share_text` 링크 비밀 제외, L611). 복사 실패 시 선택 가능한 일반 텍스트 제공 (L254).
- 발행 ≠ 카톡 전송: Owner가 `공유 완료` 수동 기록, 미공유 상태 배지/리마인더(인앱) (L254). 자동 카톡/푸시/브리핑 메일 없음 (L74).
- 정정: 별도 정정 브리핑(`correction_of`), watermark 불변 (L254, L1204).
- 공개 철회: append-only `briefing_withdrawals`와 사유, 공개 목록/공유 차단. watermark 되돌리지 않음 (L254).

### 3.5 공개 DTO
- 포털 홈 브리핑 요약 항목: `{"id","title","published_at"}` (L1293; DTO 소유 → `docs/20_github_project_baseline.md` §3.4).
- `GET Q/briefings`·`GET Q/briefings/{bid}` 응답 필드 집합은 PRD 미지정 → §6.

## §4 화면

| 경로/영역 | 대상 | API 매핑 | 필수 UX 상태 | 근거 |
|---|---|---|---|---|
| `/app/projects/{pid}/briefings` | Owner | briefings/generate-draft, PATCH, publish, copy-share, mark-shared | 초안 생성 중/수동 fallback, 열린 초안이 있으면 발행 또는 폐기 안내, 공개 미리보기, 철회/정정, 미공유 | L1368 |
| 포털 브리핑 피드(`/p/{public_id}` 공개 피드) | Visitor | `Q/briefings`, `Q/briefings/{bid}` | PUBLISHED·미철회만 표시 | L1372, L1254~1255 |
| 집중·next_check 표시부(`/app/projects/{pid}`, `/p/{public_id}`; 화면 소유 → `docs/20_github_project_baseline.md` §4) | Owner/Visitor | focus, response-slots | focus 확인 예정/휴무 공지, 경과 표시 | L1367, L1372 |

문구 규칙:
- 집중 배너 예: '현재 핵심 기능을 작업 중입니다. 남겨주신 요청은 오늘 17:00경부터 순차 확인할 예정입니다.' 답변 시각 보장 표현 금지 (L1394).
- next_reply_at 경과: '예정 시간이 지났습니다. 순차 확인 중' (L248).
- next_check_at null: '확인 예정 시간 미설정' (L248).
- 열린 초안: "기존 초안을 발행 또는 폐기" (L252).
- 클립보드 실패 시 텍스트 선택 fallback (L254, L1390). 공통 UI → `docs/80_ui_common.md`.

## §5 검증 기대값

| TC | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| T08-1 | 동시에 POST `P/focus` 2건 | project lock 직렬화, 활성 세션 1개, 먼저 생성된 세션은 종료 기록 | L247, L1111, L1468 |
| T08-2 | 활성 세션 중 새 POST `P/focus`(연장) | 이전 세션 종료, 새 세션 활성 | L203, L247 |
| T08-3 | POST `P/focus/stop` 2회 | 둘 다 204, 상태 동일 | L247 |
| T08-4 | ends_at 경과, job 미실행 | GET `P/focus` → 활성 null(현재 시각 계산) | L247 |
| T08-5 | ends_at = starts_at+25h, 또는 label 141자, 또는 next_reply_at < starts_at | 거부(400/422 구분 미정, OI-026), 세션 미생성 | L247, L510~511 |
| T08-6 | 집중 중 now > next_reply_at | next_check_at=next_reply_at, '예정 시간이 지났습니다. 순차 확인 중' 표시 | L248 |
| T08-7 | 집중 없음, 슬롯 (월 10:00), 휴무 기간이 다음 월 10:00 포함 | next_check_at은 휴무 이후 첫 슬롯 | L248 |
| T08-8 | 집중 없음, 슬롯 0개 | next_check_at=null, '확인 예정 시간 미설정' | L248 |
| T08-9 | 집중 활성 + 슬롯 존재 | next_check_at=focus.next_reply_at | L248 |
| T08-10 | PUT 슬롯에 (1,10:00) 2개, 또는 15개 | 거부, 기존 슬롯 불변 | L1111, L1191 |
| T08-11 | PATCH P briefing_days=[2,2] | 거부(조용한 중복 제거 금지) | L1111, L1123 |
| T08-12 | away_starts_at만 설정 | 거부(CHECK L458) | L248 |
| T08-13 | 집중 중 포털 접수 | 접수 성공, 미확인 수 증가, 집중 종료 후에도 유지 | L248, L1468 |
| T09-1 | 같은 scheduled_at에 스케줄러 2회 실행 | job key `briefing:{project_id}:{scheduled_at_utc}` 1건, DRAFT 1개 | L252, L1469 |
| T09-2 | 정기 초안 존재 중 generate-draft mode=manual 또는 correction_of 지정 | 409 + "기존 초안을 발행 또는 폐기" 안내 | L252, L1195 |
| T09-3 | 예정 시각 3회 놓침 | 최근 1회만 보충, 열린 초안 1개로 합침 | L252 |
| T09-4 | 이벤트 observed_at = period_end 정확히 | 해당 기간 제외(다음 기간 포함, `[start,end)`) | L252 |
| T09-5 | 발행 대기 중 새 이벤트 발생 후 발행 | 새 이벤트는 다음 브리핑 period에 포함 | L252 |
| T09-6 | 빈 기간 | '변경 없음' 기록, 자동 AI 호출 없음 | L252 |
| T09-7 | DRAFT 폐기 후 새 초안 | period_start 불변(watermark 유지) | L252 |
| T09-8 | regenerate | cutoff 확장, revision+1; 이전 revision으로 PATCH/publish 시 409 | L252, L1197~1198 |
| T09-9 | 수동 공지 발행 | watermark 전진(다음 period_start = 해당 period_end) | L252, L1469 |
| T09-10 | 정정 브리핑 발행 | watermark 불변, correction_of가 원본 참조 | L254, L1469 |
| T09-11 | 초안 source 항목을 발행 전 숨김 처리 후 publish | 발행 거부, 재검토/재생성 요구 | L253 |
| T09-12 | PUBLISHED briefing UPDATE/DELETE(일반 앱 role) | DB 예외 `frozen record` | L1032 |
| T09-13 | copy-share 결과 | 발행된 share_text와 일치 + 현재 포털 링크; 회전 후 호출 시 새 링크 | L254, L1469 |
| T09-14 | withdraw 후 GET Q/briefings, copy-share | 목록 미포함, 공유 차단 | L254, L1254, L1469 |
| T09-15 | briefings/briefing_sources DB에 포털 링크 비밀 | 저장되지 않음 | L254, L611 |

## §6 미결·PRD 불명확

1. PRD L252 수동 공지(`mode=manual`)·빈 기간 '변경 없음' vs L602~622 `briefings` DDL: `mode`(scheduled/manual)·정정 구분 외의 종류 컬럼, '변경 없음' 표시 컬럼이 없음. 저장 방식 미정. (OI-012)
2. PRD L252 watermark는 컬럼이 아닌 파생값으로 해석(마지막 비정정 PUBLISHED의 period_end). 철회된 PUBLISHED 브리핑이 watermark 계산에 포함되는지 미정(L254 "watermark는 되돌리지 않는다"로 포함 해석). (OI-072)
3. PRD L254 정정 브리핑의 period_start/period_end 산정, 원본 상태 조건(PUBLISHED만? 철회된 것도?), 정정의 정정 허용 여부 미정. (OI-073)
4. PRD L253 "초안은 편집 가능, ... revision 기록" vs L252 "재생성 시 revision 증가": PATCH 편집 시에도 revision이 증가하는지 미정(L1197 expected_revision 요구). (OI-074)
5. PRD L247 "이전 미종료 세션을 종료": `ended_early_at`에 기록하는지 `ends_at`을 바꾸는지 미정. 만료된(ends_at 경과) 세션은 대상 아님으로 해석. (OI-075)
6. PRD L247 next_reply_at "미래 시각" vs DDL L511 `next_reply_at>=starts_at`: 서버 검증 기준(현재 시각 초과 vs starts_at 이상) 차이. (OI-076)
7. PRD L248 next_check_at 계산 시 next_reply_at 자체가 휴무 기간 안인 경우 처리, 집중 중 next_reply_at 경과 후에도 next_reply_at을 유지하는지 슬롯으로 넘어가는지 미정(문언상 집중 중이면 유지). (OI-077)
8. 오류 코드 미지정: 슬롯 중복/초과, 열린 초안 시 수동·정정 생성 409, 발행 재검증 실패, 미발행/철회 브리핑 copy-share, 이미 철회된 브리핑 재철회(PK L639로 DB 거부), 비ACTIVE 프로젝트에서 집중·발행. L1123 briefing_days 중복은 "422/400" 중 미정. (OI-001·OI-026·OI-027)
9. PRD L1255 `GET Q/briefings/{bid}` "공개 발행본만": 철회된 발행본 단건 조회 차단 여부 명시 없음(L254 "공개 목록/공유 차단"). 공개 DTO 필드 집합(body_md 포함 여부 등) 미정. (OI-078)
10. PRD L200 PAUSED/COMPLETED에서 스케줄러가 초안을 생성하는지 미정(발행은 ACTIVE만). (OI-079)
11. PRD L252 "00시 예정은 전날 23시"의 요일 귀속(초안 job의 ISO 요일이 전날) — job key는 scheduled_at(예정 시각) 기준으로 해석. (OI-080)
12. PRD L1191 입력 필드명 `time` vs DDL L497 `local_time`: API/DB 이름 매핑 명시 없음(API는 `time` 사용). (OI-082)
13. PRD L254 "공개 스테이징 URL"·`staging_url_snapshot`(L612)과 `projects.staging_url`(L449)의 복사 시점 미정. (OI-081)
14. D09(L27, §5.2 L247~248)·D05 진행률 공개는 20 소유. FOCUS-01~03, BRIEF-01·02·04, UX-02(§13 L1563~1567, L1593, L1589)의 반영 위치는 본문과 일치 확인. BRIEF-04 반영 위치 "§9.2"(L1593)는 클립보드 fallback(L1390)과 일치. (해당 없음(반영 확인, 미결 아님))
15. PRD L151, L1605가 `PRD_REVIEW_V2.md`를 언급: PRD 외부 문서 참조(미확인). (OI-049)
