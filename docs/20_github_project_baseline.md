# GitHub 연동·프로젝트·계약 기준선 (20)

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §0(L17~28 D02·D04·D05), §2.2(L71~72), §4.3(L200~202), §5.1(L216~241), §6.2(L420~466, L516~601, L1040, L1088), §6.3(L1108, L1110, L1121, L1123), §7.1(L1129~1148), §7.2(L1152~1180), §7.6(L1247, L1253), §7.8(L1285~1295), §9.1(L1363~1372), §11.1(L1464~1467), §13(GH-01~10, SCOPE-01, BRIEF-03)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 PRD 절
- §5.1 M0 전체: GitHub App 권한, 설치 검증, 허용 API/필드 allowlist, 웹훅 이벤트별 처리, sync/대사, tombstone, stale 플래그와 `STALE`/`REVOKED` 구분, 공개 정책, 계약 기준선, 고객용 진행률 산식 (PRD §5.1 L216~241)
- §4.3 중 Project·GitHub connection·Baseline 상태 전이 (PRD §4.3 L200~202)
- §7.2 중 GitHub·프로젝트·기준선 엔드포인트, §7.6 포털 홈 `GET Q`, §7.8 첫 DTO(포털 홈) (PRD L1161~1180, L1253, L1285~1295)

### 1.2 모듈 경계 (참조만)
- OAuth 로그인·`oauth_attempts`(purpose=`INSTALL` 포함)·포털 토큰 발급/회전·포털 세션 → `docs/10_auth_tenant.md`
- 웹훅 수신 엔드포인트 `POST /webhooks/github`, `webhook_inbox`, `jobs`(lease·재시도·DLQ) → `docs/60_files_jobs_webhook.md`. 이 문서는 inbox에 적재된 이벤트의 **도메인 처리 규칙**만 정한다.
- 집중 모드·응답 슬롯·휴무·`next_check_at` 계산, 브리핑 → `docs/30_focus_briefing.md`
- 미확인 수(`seen_at`) → `docs/40_request_scope.md`
- 마일스톤의 검수 표시 상태(READY/CHANGES_REQUESTED/APPROVED) → `docs/50_review_signoff.md` (PRD §5.4 L311)
- 트랜잭션 TX01·TX03·TX14 원문 → `docs/02_db_core.md` §6
- 공통 오류 코드·멱등·`expected_version` → `docs/00_common.md` §4·§5·§6

### 1.3 용어
| 용어 | 정의 | 근거 |
|---|---|---|
| GitHub connection | 프로젝트의 GitHub 권한 상태. `PENDING`/`CONNECTED`/`STALE`/`REVOKED` | PRD §4.3 L201, DDL L426, L441 |
| stale 플래그 | 마지막 성공 sync 30분 초과 시 `last_sync_at` 기반으로 계산하는 **표시 전용** 플래그. 쓰기를 차단하지 않음. 연결 상태 `STALE`과 다름 | PRD §5.1 L234 |
| tombstone | 삭제 이벤트 또는 성공한 full sync에서 실제 누락이 확인된 항목에 `deleted_at`을 기록하고 행을 보존하는 것 | PRD §5.1 L224, DDL L526, L549 |
| 계약 기준선(baseline) | GitHub 캐시와 별개인 확정 버전 스냅샷(`baselines`+`baseline_items`) | PRD §5.1 L238 |
| 공개 원계약 항목 | 최초 확정 기준선에 포함된 공개 Issue 중 현재도 공개 가능한 업무 | PRD §5.1 L241 |

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`github_installations` (PRD L420~430)

```sql
CREATE TABLE github_installations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id uuid NOT NULL REFERENCES workspaces(id),
  installation_id bigint NOT NULL UNIQUE,
  account_id bigint NOT NULL,
  account_login text NOT NULL,
  status text NOT NULL CHECK (status IN ('PENDING','CONNECTED','STALE','REVOKED')),
  verified_at timestamptz,
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (workspace_id,id)
);
```

`projects` 및 인덱스 (PRD L431~466)

```sql
CREATE TABLE projects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id uuid NOT NULL REFERENCES workspaces(id),
  public_id uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
  installation_row_id uuid NOT NULL,
  github_repo_id bigint NOT NULL CHECK (github_repo_id>0),
  github_repo_full_name nonempty_text NOT NULL,
  name nonempty_text NOT NULL,
  client_company_name nonempty_text NOT NULL,
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','ACTIVE','PAUSED','COMPLETED','ARCHIVED','DISCARDED')),
  connection_status text NOT NULL DEFAULT 'PENDING' CHECK (connection_status IN ('PENDING','CONNECTED','STALE','REVOKED')),
  last_sync_at timestamptz,
  sync_cursor timestamptz,
  briefing_days smallint[] NOT NULL DEFAULT '{2,4}',
  briefing_hour_kst smallint NOT NULL DEFAULT 16 CHECK (briefing_hour_kst BETWEEN 0 AND 23),
  response_notice text CHECK (length(response_notice)<=200),
  away_starts_at timestamptz,
  away_ends_at timestamptz,
  staging_url text,
  row_version bigint NOT NULL DEFAULT 1 CHECK (row_version>0),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  UNIQUE (workspace_id,id),
  FOREIGN KEY (workspace_id,installation_row_id) REFERENCES github_installations(workspace_id,id),
  CHECK (cardinality(briefing_days) BETWEEN 1 AND 7 AND array_position(briefing_days,NULL) IS NULL
     AND briefing_days <@ ARRAY[1,2,3,4,5,6,7]::smallint[]),
  CHECK ((away_starts_at IS NULL) = (away_ends_at IS NULL)),
  CHECK (away_ends_at > away_starts_at),
  CHECK ((status IN ('COMPLETED','ARCHIVED')) = (completed_at IS NOT NULL))
);
CREATE UNIQUE INDEX uq_workspace_active_project ON projects(workspace_id)
  WHERE status IN ('ACTIVE','PAUSED');
CREATE UNIQUE INDEX uq_repo_active_project ON projects(github_repo_id)
  WHERE status IN ('ACTIVE','PAUSED');
CREATE INDEX ix_projects_workspace ON projects(workspace_id,status);
```

`milestones` (PRD L516~531)

```sql
CREATE TABLE milestones (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  github_number integer NOT NULL CHECK (github_number>0),
  github_title nonempty_text NOT NULL,
  client_title text,
  client_description text,
  client_visible boolean NOT NULL DEFAULT false,
  dev_status text NOT NULL DEFAULT 'PLANNED' CHECK (dev_status IN ('PLANNED','IN_PROGRESS')),
  github_state text NOT NULL CHECK (github_state IN ('open','closed')),
  deleted_at timestamptz,
  row_version bigint NOT NULL DEFAULT 1 CHECK (row_version>0),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id,id), UNIQUE (project_id,github_number),
  CHECK (NOT client_visible OR length(btrim(coalesce(client_title,'')))>0)
);
```

`github_items` 및 인덱스 (PRD L532~557)

```sql
CREATE TABLE github_items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  milestone_id uuid,
  kind text NOT NULL CHECK (kind IN ('ISSUE','PR')),
  github_number integer NOT NULL CHECK (github_number>0),
  node_id nonempty_text NOT NULL,
  github_title nonempty_text NOT NULL,
  github_url text NOT NULL,
  state text NOT NULL CHECK (state IN ('open','closed')),
  state_reason text,
  labels jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(labels)='array'),
  client_visible boolean NOT NULL DEFAULT false,
  client_title text,
  source_updated_at timestamptz NOT NULL,
  closed_at timestamptz,
  merged_at timestamptz,
  deleted_at timestamptz,
  row_version bigint NOT NULL DEFAULT 1 CHECK (row_version>0),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id,id), UNIQUE (project_id,kind,github_number), UNIQUE (project_id,node_id),
  FOREIGN KEY (project_id,milestone_id) REFERENCES milestones(project_id,id),
  CHECK (NOT client_visible OR length(btrim(coalesce(client_title,'')))>0),
  CHECK (merged_at IS NULL OR (kind='PR' AND state='closed'))
);
CREATE INDEX ix_gh_items ON github_items(project_id,kind,state);
```

`github_item_events` 및 인덱스 (PRD L558~569)

```sql
CREATE TABLE github_item_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  item_id uuid NOT NULL,
  item_version bigint NOT NULL,
  event_kind text NOT NULL,
  observed_at timestamptz NOT NULL DEFAULT now(),
  safe_state jsonb NOT NULL CHECK (jsonb_typeof(safe_state)='object'),
  UNIQUE(project_id,id), UNIQUE(item_id,item_version),
  FOREIGN KEY(project_id,item_id) REFERENCES github_items(project_id,id)
);
CREATE INDEX ix_item_events_period ON github_item_events(project_id,observed_at);
```

`baselines` 및 인덱스 (PRD L570~588)

```sql
CREATE TABLE baselines (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  version integer NOT NULL CHECK (version>0),
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','CONFIRMED','SUPERSEDED')),
  contract_summary text NOT NULL DEFAULT '',
  exclusions jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(exclusions)='array'),
  revision_limit integer NOT NULL CHECK (revision_limit>=0),
  revision_policy text NOT NULL,
  change_reason nonempty_text NOT NULL,
  confirmed_by uuid REFERENCES users(id),
  confirmed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id), UNIQUE(project_id,version),
  CHECK ((status='DRAFT' AND confirmed_at IS NULL AND confirmed_by IS NULL)
     OR (status<>'DRAFT' AND confirmed_at IS NOT NULL AND confirmed_by IS NOT NULL))
);
CREATE UNIQUE INDEX uq_baseline_current ON baselines(project_id) WHERE status='CONFIRMED';
CREATE UNIQUE INDEX uq_baseline_draft ON baselines(project_id) WHERE status='DRAFT';
```

`baseline_items` (PRD L589~601)

```sql
CREATE TABLE baseline_items (
  project_id uuid NOT NULL,
  baseline_id uuid NOT NULL,
  item_id uuid NOT NULL,
  milestone_id uuid,
  title_snapshot nonempty_text NOT NULL,
  scope_description text NOT NULL DEFAULT '',
  public_at_confirmation boolean NOT NULL DEFAULT false,
  PRIMARY KEY(baseline_id,item_id),
  FOREIGN KEY(project_id,baseline_id) REFERENCES baselines(project_id,id),
  FOREIGN KEY(project_id,item_id) REFERENCES github_items(project_id,id),
  FOREIGN KEY(project_id,milestone_id) REFERENCES milestones(project_id,id)
);
```

소유 테이블에 딸린 트리거 (PRD L1040, L1088)

```sql
CREATE TRIGGER protect_baseline BEFORE UPDATE OR DELETE ON baselines FOR EACH ROW EXECUTE FUNCTION protect_frozen_record();
CREATE TRIGGER protect_baseline_items BEFORE INSERT OR UPDATE OR DELETE ON baseline_items FOR EACH ROW EXECUTE FUNCTION protect_frozen_child();
```

- `touch_updated_at` 트리거는 `github_installations`, `projects`, `milestones`, `github_items`에 DO 블록으로 일괄 생성된다(PRD L991~996). 함수·DO 블록 원문 → `docs/02_db_core.md` §4
- `protect_frozen_record()`, `protect_frozen_child()` 함수 원문 → `docs/02_db_core.md` §4 (PRD L1026~1039, L1064~1087)
- 효과: `baselines`는 `status<>'DRAFT'`이면 UPDATE/DELETE 거부, 단 `CONFIRMED→SUPERSEDED`에서 status 외 변경이 없으면 허용 (PRD L1029~1031). `baseline_items`는 부모 기준선이 DRAFT일 때만 INSERT/UPDATE/DELETE 허용 (PRD L1067~1075). `qb_retention`만 확정본 DELETE 가능 (PRD L1035, L1071)

### 2.2 Project 상태 전이 (PRD §4.3 L200, §7.2 L1168~1170)

| 현재 | 다음 | API | 조건 | 근거 |
|---|---|---|---|---|
| (없음) | DRAFT | POST `W/projects` | 초기 sync outbox 생성 | L1164, L222 |
| DRAFT | ACTIVE | POST `P/activate` | repo 초기 sync 완료, Owner가 공개 이슈/마일스톤과 기준선 직접 확정, 활성 한도(워크스페이스당 ACTIVE+PAUSED 1개, repo 중복 활성 금지), 기준선 확정·토큰 발급과 원자 처리(TX01) | L222, L71~72, L462~465, L1108, L1168 |
| ACTIVE | PAUSED | POST `P/status` action=PAUSE | expected_version | L200, L1169 |
| PAUSED | ACTIVE | POST `P/status` action=RESUME | expected_version | L200, L1169 |
| ACTIVE/PAUSED | COMPLETED | POST `P/status` action=COMPLETE | 활성 검수·미완료 접수/외부 작업 정리 필요(TX14), `completed_at` 설정 | L200, L460, L1121 |
| COMPLETED | ARCHIVED | POST `P/status` action=ARCHIVE | `completed_at` 유지 | L200, L460 |
| DRAFT | DISCARDED | POST `P/discard` | DRAFT만, `completed_at` NULL 유지, 물리 삭제 없음 | L200, L1170, L1121 |

상태별 허용 범위 (PRD §4.3 L200, §2.2 L71):
- DRAFT: 공개/접수 불가.
- ACTIVE: 신규 요청/검수/발행·집중 및 검수 승인·반려·APPROVE OTP 발급 가능(ACTIVE만).
- PAUSED: 읽기 및 기존 요청 조회·증빙 다운로드, Owner 기존 회신/철회만. READY 검수 버전은 유지하여 RESUME 후 진행.
- COMPLETED/ARCHIVED: 보존기간 동안 읽기 전용.
- DISCARDED: 종단·읽기 불가·목록 제외.
- ACTIVE 이후 repo 교체 금지, 연결 권한 복원만 가능. 새 repo는 새 프로젝트로 등록 (L222).

### 2.3 GitHub connection 상태 전이 (PRD §4.3 L201, §5.1 L231, L234)

| 현재 | 다음 | 원인 | 근거 |
|---|---|---|---|
| PENDING | CONNECTED | 설치·repo 권한 서버 검증 완료 | L201, L221 |
| CONNECTED | STALE | 설치 일시정지·repo 접근 불가 등 권한 재검증 필요(권한 이벤트에 의해서만) | L201, L231, L234 |
| STALE | CONNECTED | 권한 재검증 성공 | L201 |
| (any) | REVOKED | 권한 해제(즉시) | L201, L234 |
| REVOKED | CONNECTED | 재검증 후, 복구 후 전체 대사 | L201, L234, L1172 |

- 쓰기(Issue 생성 등)는 `CONNECTED`에서만 허용; PENDING/STALE/REVOKED 차단. 워커는 GitHub write 직전 프로젝트/연동 상태 재검증 (L201, L234).
- 동기화 지연(stale 플래그)은 쓰기를 차단하지 않으며 공개 기존 발행 기록은 유지하고 최신성만 안내 (L201, L234).

### 2.4 Baseline 상태 전이 (PRD §4.3 L202, §5.1 L239, §7.2 L1177~1180)

| 현재 | 다음 | API | 조건 | 근거 |
|---|---|---|---|---|
| (없음) | DRAFT | POST `P/baselines` | 프로젝트당 DRAFT 1개(`uq_baseline_draft`); 최초 생성 시 `change_reason`="최초 계약 기준선", `revision_policy`="" | L239, L588, L1177 |
| DRAFT | CONFIRMED (최초) | POST `P/activate` | DRAFT 프로젝트의 최초 확정 | L1168, L1179 |
| DRAFT | CONFIRMED (후속) | POST `P/baselines/{bid}/confirm` | ACTIVE 프로젝트, 변경 사유 필수, 기존 CONFIRMED는 SUPERSEDED, 수정 원장 합계 <= 새 한도(TX03) | L239, L1110, L1179, L285 |
| CONFIRMED | SUPERSEDED | (신규 확정 시 자동) | status 외 변경 금지(트리거) | L202, L1030 |
| DRAFT | (삭제) | POST `P/baselines/{bid}/discard` | DRAFT만 삭제 | L1180 |

- 확정 내용/항목 수정 금지, 새 version 작성 (L202). 프로젝트당 CONFIRMED 1개(`uq_baseline_current`, L587).

### 2.5 관련 트랜잭션 → `docs/02_db_core.md` §6
- TX01 프로젝트 생성/활성화·연동 (L1108), TX03 계약 기준선 확정 (L1110), TX14 종료/폐기 (L1121).
- `row_version` 있는 엔티티(projects, milestones, github_items)는 갱신 시 +1 (L1123).

## §3 API

공통: base `/api/v1`, `P`=`/app/projects/{pid}`, `W`=`/app/workspaces/{wid}`, `Q`=`/portal/{public_id}`. 시간 입력 오프셋 필수(없으면 422), mutating 요청 `Idempotency-Key`·`X-CSRF-Token`·Origin, PATCH는 `expected_version`, 비동기 202, 오류 형식·공통 코드(401/403/404/409/422/429) → `docs/00_common.md` §5·§6 (PRD L1129~1148). `P` 하위는 workspace 소속을 서버가 조인 검증하며 타 테넌트 객체는 404 (L182, L1152). DISCARDED 프로젝트는 목록 제외·읽기 불가(404) (L1152).

### 3.1 엔드포인트 표

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| POST | `/app/workspaces/{wid}/github/install-intent` | Owner | — | 서버 발급 설치 state(10분·1회, workspace/user 바인딩) 및 이동 URL (L221, L1161) | 201 | 공통 |
| GET | `/auth/github/install/callback` | Owner(state) | state, callback 파라미터 | callback의 installation_id 불신; user access token으로 `/user/installations`, `/user/installations/{id}/repositories` 재조회, GitHub user ID 일치·설치 상태/앱 ID·repo 관리/쓰기 권한 확인; installation을 한 workspace에 귀속(타 workspace 연결 금지) (L221, L1162) | 303 | state 변조·재사용·검증 실패 거부(T04), 코드 미정(OI-001) |
| GET | `/app/workspaces/{wid}/github/repos` | Owner | — | 검증된 설치 및 접근 가능 repo 목록 (L1163) | 200 | 공통 |
| POST | `/app/workspaces/{wid}/projects` | Owner | name, client_company_name, installation_row_id, github_repo_id | DRAFT 생성 및 초기 sync outbox (L1164) | 201 + sync 상태 | 공통 |
| GET | `/app/workspaces/{wid}/projects` | Owner | 상태 필터, 페이지 | DISCARDED 제외 목록 (L1165) | 200 | 공통 |
| GET | `/app/projects/{pid}` | Owner | — | 설정(휴무 기간/공지 포함), 현재 baseline, 연결 상태/마지막 sync 및 stale 표시, 링크 prefix, unread count, row_version (L1166) | 200 | 404(DISCARDED·타 테넌트) |
| PATCH | `/app/projects/{pid}` | Owner | name, client_company_name, briefing_days/hour, staging_url, response_notice, away_starts_at, away_ends_at, expected_version | 부분 변경; briefing_days 중복 거부(조용한 정렬·중복 제거 금지) (L1167, L1111, L1123) | 200 | 409 `VERSION_CONFLICT`; briefing_days 중복 400/422 구분 미정(L1123, OI-026) |
| POST | `/app/projects/{pid}/activate` | Owner | draft_baseline_id | 첫 기준선 확정·활성 한도 확인·포털 token 발급 원자 처리(TX01) (L1168, L1108) | 200 | 워크스페이스 활성 한도 초과 409 `LIMIT_ACTIVE_PROJECT`(L1143); 같은 repo 중복 활성은 거부(코드 미정, OI-002); 초기 sync 미완료 시 코드 미정(OI-027) |
| POST | `/app/projects/{pid}/status` | Owner | action=PAUSE/RESUME/COMPLETE/ARCHIVE, expected_version | §2.2 전이표 (L1169) | 200 | 409 `VERSION_CONFLICT`(L1143); 허용되지 않는 전이는 거부(코드 미정, OI-027) |
| POST | `/app/projects/{pid}/discard` | Owner | — | DRAFT만 DISCARDED, completed_at NULL, 물리 삭제 없음 (L1170) | 200 | DRAFT 아님 거부(코드 미정, OI-027) |
| POST | `/app/projects/{pid}/github/sync` | Owner | — | 명시적 full sync 요청, 중복 실행 방지 (L1171) | 202 | 공통 |
| POST | `/app/projects/{pid}/github/reconnect` | Owner | — | 검증된 동일 installation/repo 복원, 재검증 작업 (L1172) | 202 | 공통 |
| GET | `/app/projects/{pid}/github/items` | Owner | kind, state, visibility, 페이지 | 캐시 항목 목록 (L1173) | 200 | 공통 |
| PATCH | `/app/projects/{pid}/github/items/{iid}` | Owner | client_title, client_visible, expected_version | 공개 정책 명시 설정 (L1174, L240) | 200 | 409 `VERSION_CONFLICT`; client_visible=true인데 client_title 공백이면 거부(CHECK L554) |
| GET | `/app/projects/{pid}/milestones` | Owner | — | GitHub 메타/고객 표시/검수 상태, row_version (L1175) | 200 | 공통 |
| PATCH | `/app/projects/{pid}/milestones/{mid}` | Owner | client_title, client_description, client_visible, dev_status, expected_version | 고객 표시 정보 설정 (L1176) | 200 | 409 `VERSION_CONFLICT`(T01 L1461); client_visible=true인데 client_title 공백이면 거부(CHECK L530) |
| GET | `/app/projects/{pid}/baselines` | Owner | — | 기준선 목록 (L1177) | 200 | 공통 |
| POST | `/app/projects/{pid}/baselines` | Owner | (현재 확정본 복제 가능) | 새 draft 생성; 최초 DRAFT는 change_reason="최초 계약 기준선", revision_policy="" (L1177, L239) | 201 | DRAFT 중복 시 거부(`uq_baseline_draft` L588), 코드 미정(OI-027) |
| GET | `/app/projects/{pid}/baselines/{bid}` | Owner | — | 기준선 상세 (L1178) | 200 | 공통 |
| PATCH | `/app/projects/{pid}/baselines/{bid}` | Owner | summary, exclusions, revision_limit/policy, change_reason, items[] 전체 변경, 예상 revision(ETag) | DRAFT만 변경 (L1178, L202) | 200 | 확정본 변경 거부(트리거 L1029), 코드 미정(OI-027); ETag 기준 미정(OI-004) |
| POST | `/app/projects/{pid}/baselines/{bid}/confirm` | Owner | — | ACTIVE의 후속 기준선 확정(TX03) (L1179, L1110) | 200 | 수정 원장 합계 > 새 한도면 확정 금지(L285), 코드 미정(OI-027) |
| POST | `/app/projects/{pid}/baselines/{bid}/discard` | Owner | — | DRAFT만 삭제 (L1180) | 204 | 공통 |
| GET | `/portal/{public_id}` | Visitor(portal session) | — | 공개 브랜딩, focus, next_check_at, response_notice(휴무 공지), progress, last_sync 및 stale 표시, 공개 마일스톤/브리핑 요약 (L1253) | 200 (DTO §3.4) | 401 `SESSION_REQUIRED`/`SESSION_EXPIRED`, 410 `LINK_EXPIRED`(L1140, L1144) |

### 3.2 GitHub 연동 비즈니스 규칙 (PRD §5.1)

**App 권한** (L220): repository `Metadata: read`, `Issues: read/write`, `Pull requests: read`; 계정 `Email addresses: read`; `Contents` 미요청; Projects v2/organization 권한 제외. 권한이 소스코드 접근을 불가능하게 하지 않으므로 코드를 수집·저장·전송하지 않는 정책 적용. 보안 PoC 통과 전 NDA 보장 표현 금지.

**설치 검증** (L221): §3.1 install callback 행 참조. 해당 repo로 좁힌 installation token 발급·메모리 캐시·만료 전 갱신, private key는 KMS/secret manager. 다른 조직 설치가 필요하면 조직 관리자 설치 요청 후 재확인. 임시 user access token은 설치 권한 확인 후 폐기 (L186).

**허용 API** (L223): 설치/repo 식별·권한 확인; `/repos/{owner}/{repo}/milestones`, `/issues`, `/pulls` 목록 및 단일 GET; Issue 생성 POST; 생성 결과 대사용 Issue 조회. 목록 pagination 전체 처리. Issue 대사 시 marker 존재 판정 예외 → `docs/40_request_scope.md` (L1230).

**저장 허용 필드** (L223): repo ID, issue/PR number·node ID, title, state/state_reason, labels(이름), milestone number, updated_at/closed_at/merged_at, GitHub URL(개발자용). 그 외(Issue/PR 본문, 댓글, diff/patch, files/contents/commits/logs, 첨부 다운로드)는 수집 금지, 응답의 비허용 필드는 즉시 폐기. Issue 생성 시 Owner 승인 텍스트만 외부 전송.

**Issue/PR 구분** (L223): Issue list의 `pull_request` 포함 항목은 Issue 집계 제외. PR은 독립 진행률 항목 아님. PR 연결은 개발자 확인/선택으로만, 자동 연결 추측 금지.

**웹훅 도메인 처리** (L224~232): 서명·delivery 검증·inbox 적재 → `docs/60_files_jobs_webhook.md`. 처리 워커 규칙:
- 이벤트/install/repo 매핑 검증. 아직 귀속되지 않은 설치 이벤트는 민감 payload 없이 수신 상태만 기록하고 연결 검증 후 전체 sync.
- 순서 역전·누락 방지: 현재 GitHub 원본 조회 후 upsert, `source_updated_at` 비교; 같은 시각 충돌은 원본 조회 우선.

| 이벤트 | 처리 | 근거 |
|---|---|---|
| issues opened/edited/closed/reopened/labeled/unlabeled/milestoned/demilestoned/deleted 등 | 최신 원본 필드로 갱신; 삭제 tombstone; 완료→재오픈 반영 | L228 |
| pull_request opened/edited/closed/reopened 등 | 최신 원본 갱신, merged_at 확인; closed-unmerged는 완료 아님 | L229 |
| milestone created/edited/closed/opened/deleted 등 | 내부 메타 갱신; 고객 표시명/검수 상태 자동 변경 금지 | L230 |
| installation / installation_repositories / repository | 권한 재검증, suspend/remove/repo 불가 시 STALE/REVOKED 및 쓰기 중단; rename은 ID 유지 | L231 |
| 누락/429/장애 | 15분 증분 재동기화(overlap 5분), 매일 전체 대사; rate limit·Retry-After 준수; 실패 delivery 재전송 수집 작업; 마지막 성공 표시 | L232 |

**sync·대사·tombstone** (L224, L234):
- sync cursor(`projects.sync_cursor`)는 완전 성공한 범위만 전진.
- 초기·전체 sync는 현재 상태 재구성. `github_item_events`는 실제 관측된 변경만 기록, 과거 발생 시각 추정 금지. 누락 구간은 '동기화 복구 후 확인'으로 표현, 완전 복원 보장하지 않음.
- 누락 확인(→tombstone)은 성공한 full sync 종료 시점에만; 부분 실패에서 일괄 삭제 금지. tombstone은 기존 baseline·증빙 FK 보존.
- stale 플래그: 마지막 성공 30분 초과, 표시 전용. `STALE`은 권한 재검증 필요 시에만, 권한 해제는 즉시 `REVOKED`, 복구 후 전체 대사.

### 3.3 공개 정책·기준선·진행률 규칙

**공개 정책** (L240):
- `github_items.client_visible`·`client_title`은 Owner가 명시 설정. 최초 import의 모든 신규 이슈는 미선택·비공개, 자동 계약 포함 금지 (L238).
- 기준선 `public_at_confirmation`은 확정 당시 값 고정. 실시간 공개는 현재 공개 플래그와 기준선 공개 여부를 **모두** 충족해야 함.
- 내부 기술 제목/labels/URL은 포털에 반환 금지. 브리핑 초안 입력도 공개 승인 데이터만.
- 마일스톤은 별도 `client_visible`과 승인된 고객명. 공개되지 않은 상위 마일스톤의 항목은 진행률/브리핑에서 제외.
- 공개 여부 변경은 이후 뷰/초안에만 적용; 발행 기록은 자동 재작성하지 않음(유출 시 공개 철회 이벤트 → `docs/30_focus_briefing.md`). 숨김 후 기존 고객이 본 자료를 회수할 수 없음을 안내.
- 증빙은 승인 권한에 한해 기존 보존(공개 여부 변경과 무관) (L240). 증빙 접근 규칙 → `docs/50_review_signoff.md`.

**계약 기준선** (L238~239, L1110, L285):
- 확정 스냅샷에 계약 요약, 제외 조건, 수정 한도, 공개 여부, Owner가 검수한 고객용 항목 제목 및 마일스톤 매핑을 보존.
- 최초 버전은 원계약; 후속 버전은 실제 합의된 변경만(변경 사유 필수).
- 기준선 항목은 Issue kind만 선택, 근거/공개 여부 검증 (TX03 L1110).
- 새 기준선은 기존 수정 사용량 유지; 한도 하향이 사용량보다 적으면 확정 금지 (L285).
- 각 요청 분석/판정은 사용한 baseline version과 근거 항목 ID를 고정(→ `docs/40_request_scope.md`). AI OUT_OF_SCOPE는 계약 변경 아님 (L239).

**고객용 진행률** (L241):
- 후보: 최초 확정 기준선에 포함된 공개 Issue 중 현재도 공개 가능한 업무.
- 분모 N = 후보 중 현재 공개 및 공개 마일스톤 조건 충족 항목(삭제 tombstone 포함).
- 분자 C = 현재 GitHub `closed` 이고 `state_reason=completed`인 삭제되지 않은 Issue.
- 완료 아님: duplicate/not_planned, 완료 사유 NULL, reopened, deleted. PR 제외.
- `percent = round(100*C/N)` (half-up). N=0 → `progress=null`, '진척 산정 전'.
- 추가 합의 작업은 별도 마일스톤/브리핑(원계약 분모 변경 없음).
- 최신 sync 실패 시 마지막 성공 상태 기반 수치와 기준 시각, 최신성 경고.
- GitHub 완료는 고객 검수 승인·납품 완료를 뜻하지 않음.

### 3.4 포털 홈 DTO (PRD §7.8 첫 예시 L1285~1295)

```json
{
  "project_name":"고객용 프로젝트명",
  "status":"ACTIVE",
  "focus":{"active":true,"label":"결제 연동 작업 중","ends_at":"2026-12-09T17:00:00+09:00"},
  "next_check_at":"2026-12-09T17:30:00+09:00",
  "progress":{"percent":60,"completed":3,"total":5,"basis":"PUBLIC_ORIGINAL_SCOPE","as_of":"2026-12-09T12:00:00+09:00","stale":false},
  "milestones":[{"id":"<uuid>","title":"회원 기능","status":"IN_PROGRESS"}],
  "briefings":[{"id":"<uuid>","title":"이번 주 진행 사항","published_at":"2026-12-09T11:00:00+09:00"}]
}
```

| 필드 | 의미 | 근거 |
|---|---|---|
| project_name | 고객용 프로젝트명 | L1287 |
| status | 프로젝트 상태 enum | L1288, L440 |
| focus | 활성 집중 세션(active, label, ends_at); 계산 규칙 → `docs/30_focus_briefing.md` | L1289 |
| next_check_at | 다음 확인 예정; 계산 → `docs/30_focus_briefing.md` | L1290 |
| progress.percent / completed / total | `round(100*C/N)`, C, N; N=0이면 `progress=null` | L1291, L241 |
| progress.basis | `PUBLIC_ORIGINAL_SCOPE` | L1291 |
| progress.as_of / stale | 기준 시각(마지막 성공 sync), stale 플래그 | L1291, L234, L241 |
| milestones[] | 공개 마일스톤 id, 고객용 title, 표시 status(산출 → `docs/50_review_signoff.md`) | L1292, L311 |
| briefings[] | 공개(PUBLISHED·미철회) 브리핑 요약 | L1293, L1254 |

- 포털 DTO 테스트는 허용 필드의 정확한 집합 및 비공개 sentinel 검사 (L1305). 내부 기술 제목/labels/URL 미포함 (L240).

## §4 화면 (PRD §9.1 L1363~1372)

| 경로 | 대상 | API 매핑 | 필수 UX 상태 | 근거 |
|---|---|---|---|---|
| `/app` | Owner | me, `W/projects` | 활성 1개 제한, DRAFT/종료 프로젝트 분리, DISCARDED 목록 제외, 빈 상태 | L1365 |
| `/app/projects/new` | Owner | install-intent, repos, create, sync, baselines, activate | 연결 권한 부족/조직 승인 대기, sync 진행, 기준선 확인("완료 사유 없음(NULL)으로 닫힌 이슈 n건" 경고), DRAFT 폐기, 공개 미리보기 | L1366, L241 |
| `/app/projects/{pid}` | Owner | P, token copy/rotate/revoke, focus, response-slots, status | 링크 복사/회전 확인, 미확인 수, 권한 상태와 오래된 sync 구분, "삭제된 원계약 항목 n건" 안내, 휴무 기간/공지 설정, 읽기 전용 | L1367, L241 |
| `/p/{public_id}` | Visitor | session/exchange, Q, briefings | 링크 만료/재발급 요청 안내, focus 확인 예정/휴무 공지, progress null/동기화 stale 표시, 공개 피드 | L1372 |

- 진행률 UI 문구: '공개된 원계약 항목 완료율' 및 C/N, 숨김으로 수치가 변할 수 있음을 안내; N=0이면 '진척 산정 전' (L241).
- 권한 상태(STALE/REVOKED)와 오래된 sync(stale 플래그)를 구분 표시 (L1367, L234).
- 링크 복사/회전 UI의 동작 규칙 → `docs/10_auth_tenant.md`. 집중·next_check·휴무 공지 표시부 → `docs/30_focus_briefing.md` §4. 공개 피드 → `docs/30_focus_briefing.md` §4. 공통 UI·토큰·문구 → `docs/80_ui_common.md`.

## §5 검증 기대값

| TC | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| T04-1 | install callback에 위조 installation_id(사용자 `/user/installations`에 없음) | 연결 거부, `github_installations` 행 미생성 | L221, L1464 |
| T04-2 | 사용자 설치에 포함되지 않은 다른 repo의 github_repo_id로 `POST W/projects` | 거부 | L221, L1464 |
| T04-3 | repo 관리/쓰기 권한 없는 사용자 | 거부 | L221, L1464 |
| T04-4 | 이미 다른 workspace에 귀속된 installation 연결 시도 | 거부(`installation_id` UNIQUE, L423) | L221 |
| T04-5 | private repo에서 PR files API 권한 PoC | 수집·로그·LLM 입력에 patch/diff 없음 | L223, L1464 |
| T04-6 | 같은 workspace에 ACTIVE/PAUSED 프로젝트가 있는 상태에서 두 번째 프로젝트 activate, 또는 다른 프로젝트가 같은 repo로 activate | 워크스페이스 한도: 409 `LIMIT_ACTIVE_PROJECT`(`uq_workspace_active_project`, L1143). 같은 repo 중복: 거부(`uq_repo_active_project`), 코드 미정(OI-002) | L462~465, L1143, L1464 |
| T05-1 | 같은 `X-GitHub-Delivery` 2회 | 동일 ACK, 도메인 반영 1회 | L160, L1465 |
| T05-2 | 순서 역전 이벤트(오래된 이벤트가 나중 도착) | 원본 조회 후 upsert, `source_updated_at`이 더 오래된 값으로 덮이지 않음 | L224 |
| T05-3 | worker crash·Redis wipe 후 | DB sweeper 재enqueue, inbox 처리 job lease 복구 | L161, L1465 |
| T05-4 | GitHub 429 | Retry-After 준수, 재시도 | L163, L232 |
| T05-5 | 설치 suspend → unsuspend | STALE → 재검증 후 CONNECTED, 복구 후 전체 대사; STALE 동안 Issue 쓰기 차단 | L201, L231, L234 |
| T05-6 | 설치 remove | 즉시 REVOKED, 쓰기 중단; 기존 공개 발행 기록 유지 | L201, L234 |
| T05-7 | full sync 부분 실패 | tombstone 일괄 기록 없음, sync_cursor 미전진 | L224, L234 |
| T05-8 | full sync 성공 후 GitHub에서 사라진 이슈 | `deleted_at` 기록, baseline_items FK 유지 | L224 |
| T05-9 | 마지막 성공 sync 31분 경과, 권한 정상 | stale 플래그 true, connection_status=CONNECTED, 쓰기 허용 | L234, L1465 |
| T05-10 | closed→reopened | 진행률에서 완료 제외 | L228, L241 |
| T06-1 | 기준선 확정 후 GitHub에 신규 이슈 생성 | 신규 이슈 `client_visible=false`, 확정 기준선에 미포함 | L238, L1466 |
| T06-2 | CONFIRMED baseline UPDATE/DELETE, 해당 baseline_items INSERT/UPDATE/DELETE(일반 앱 role) | DB 예외(`frozen record`/`frozen baseline item`) | L1029~1036, L1067~1075, L1466 |
| T06-3 | 후속 version 확정 | 이전 CONFIRMED → SUPERSEDED, 새 version CONFIRMED, 수정 사용량 유지; 사용량 > 새 한도면 확정 거부 | L239, L285, L1110 |
| T06-4 | 최초 `POST P/baselines` | change_reason="최초 계약 기준선", revision_policy="" | L239, L1177 |
| T06-5 | 동시에 두 activate 요청 | 최대 1개만 ACTIVE | L462, L1466 |
| T06-6 | DRAFT 프로젝트 discard 후 GET P·GET W/projects | GET P 404(해석: L1152 "읽기 불가" + L1142 404 `NOT_FOUND` "존재 여부 구분 금지" 규약 적용), 목록 제외, 행 존재·completed_at NULL | L200, L1142, L1152, L1466 |
| T07-1 | client_visible=false 이슈 또는 비공개 마일스톤 하위 공개 이슈 | GET Q DTO·진행률 N/C·AI 입력·브리핑에 없음 | L240, L1467 |
| T07-2 | N=0 | `progress=null` | L241 |
| T07-3 | N=5, completed 3(state_reason=completed), 1 closed(not_planned), 1 closed(NULL) | percent=60, completed=3, total=5 | L241 |
| T07-4 | 기준선 Issue에 연결된 PR merged | 진행률 변화 없음(PR 제외) | L223, L241 |
| T07-5 | 추가 합의 기준선(v2) 항목 완료 | 원계약 분모/분자 변화 없음 | L241 |
| T07-6 | 완료 사유 NULL로 닫힌 이슈가 있는 기준선 확정 화면 | "완료 사유 없음(NULL)으로 닫힌 이슈 n건" 경고 | L241 |
| T07-7 | 원계약 항목 tombstone | N 포함, C 제외, Owner 화면 "삭제된 원계약 항목 n건" | L241 |
| T07-8 | half-up 경계: C=1, N=8 (12.5) | percent=13 | L241 |

## §6 미결·PRD 불명확

1. PRD L201·L441 vs L426: 연결 상태가 `projects.connection_status`와 `github_installations.status` 두 곳에 같은 enum으로 존재. 어느 쪽이 쓰기 허용 판정의 기준인지, 동기화 방법 미정(PRD 근거 없음). (OI-003)
2. PRD L1178 vs L570~586: `PATCH P/baselines/{bid}`는 "예상 revision(ETag)"를 요구하나 `baselines` 테이블에 revision/row_version 컬럼이 없음. ETag 산출 기준 미정. (OI-004)
3. PRD L201 "→ REVOKED; 재검증 후 CONNECTED": REVOKED에서 CONNECTED 복귀가 허용되는지(L1172 reconnect와의 관계) 문장 해석이 모호. 본 문서는 L234 "복구 후 전체 대사"를 근거로 허용으로 기술. (OI-068)
4. PRD L71 "새 활성 프로젝트 생성은 이전 프로젝트 종료/보관 후 가능" vs L462~465 부분 unique는 ACTIVE/PAUSED만 제한: ACTIVE 존재 중 DRAFT 생성(`POST W/projects`) 허용 여부 미정. 같은 repo의 DRAFT 중복 생성 허용 여부도 미정. (OI-002)
5. PRD L241 분모 조건 "공개 마일스톤 조건 충족": `milestone_id`가 NULL인 공개 Issue의 포함 여부, 마일스톤이 tombstone(`deleted_at`)된 경우 처리 미정. (OI-011)
6. PRD L241 "최초 확정 기준선": 후속 기준선(v2+)에서 원계약 항목이 제거된 경우에도 v1 기준으로 분모에 남는지 명시 없음(문언상 v1 고정으로 해석). (OI-011)
7. PRD L1253 vs L1285~1295: GET Q 설명에 "공개 브랜딩", `response_notice`, last_sync가 있으나 §7.8 DTO 예시에는 `response_notice`·브랜딩 필드(`client_company_name` 등) 없음. 정확한 필드 집합 미정(L1305는 정확한 집합 테스트 요구). (OI-069)
8. PRD L1291 `progress.as_of`가 `last_sync_at`인지 계산 시각인지 미정. `progress=null`일 때 `stale`/`as_of` 표기 방법 미정. (OI-069)
9. PRD L563 `github_item_events.event_kind`는 자유 text; 허용 값 목록과 `safe_state` 구조 미정(PRD 근거 없음). `item_version`과 `github_items.row_version`의 관계도 명시 없음. (OI-070)
10. PRD L1110 "Issue kind만 선택"은 DDL(baseline_items)로 강제되지 않음 → 서비스 검증 필수. 위반 시 오류 코드 미정. (OI-027)
11. 엔드포인트별 오류 코드 미지정: install callback 실패, activate 시 초기 sync 미완료, baseline confirm 한도 위반, DRAFT 중복 생성, 확정 baseline PATCH, CONNECTED 아님에서의 쓰기 요청. PRD §7.1 일반 코드 외 지정 없음. (OI-001·OI-027)
12. PRD L1123 `briefing_days` 중복 "422/400" 중 어느 것인지 미정. (OI-026)
13. PRD L17~28 D05 적용 위치는 "§5.2"이나 진행률 산식 본문은 §5.1 L241에 있음(§13 BRIEF-03 L1568은 §5.1로 일치). 반영 자체는 확인됨, 적용 위치 표기 불일치. (OI-048)
14. D02(L20, §5.1 L220~223)·D04(L22, §5.1 L238~239) 반영 확인. GH-01~GH-10, SCOPE-01, BRIEF-03(§13 L1530~1568)의 반영 위치는 본문과 일치 확인. (해당 없음(반영 확인, 미결 아님))
15. PRD L151, L1605가 `PRD_REVIEW_V2.md`를 언급: PRD 외부 문서 참조(미확인). (OI-049)
16. PRD L1166 GET P "unread count"의 산식은 40 소유(L248 `seen_at IS NULL`), "링크 prefix"는 10 소유 — 응답 필드명 미정. (OI-071)
