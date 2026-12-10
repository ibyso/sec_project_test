# DB 공통 — ERD·테이블 색인·DOMAIN·trigger 함수·role·트랜잭션 규약

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §6.1(L342~L369), §6.2 공통부(L371~L376, L988~L1100 중 함수·DO 블록·role 주석), §6.3(L1102~L1123), §4.3 총칙 일부(L212), §10.2~§10.3 관련 줄(L1423~L1437), §11.1 T20(L1480), §14(L1617~L1620)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 ERD·데이터 책임

PRD §6.1 ERD 원문(L344~L367):

```mermaid
erDiagram
  users ||--o| workspaces : owns
  workspaces ||--o{ github_installations : binds
  workspaces ||--o{ projects : manages
  github_installations ||--o{ projects : authorizes
  projects ||--o{ portal_tokens : issues
  portal_tokens ||--o{ portal_sessions : authorizes
  projects ||--o{ milestones : has
  projects ||--o{ github_items : caches
  projects ||--o{ baselines : versions
  baselines ||--o{ baseline_items : freezes
  github_items ||--o{ baseline_items : references
  projects ||--o{ focus_sessions : tracks
  projects ||--o{ briefings : publishes
  projects ||--o{ client_requests : receives
  client_requests ||--o{ request_items : decomposes
  request_items ||--o{ scope_decisions : decides
  request_items ||--o| issue_operations : creates
  request_items ||--o{ request_messages : replies
  milestones ||--o{ review_versions : freezes
  review_versions ||--o| signoffs : approves
  signoffs ||--o{ pdf_artifacts : renders
```

데이터 책임 원칙(PRD §6.1 L369 원문):

> 원칙: workspace는 결제/협업 확장의 루트, project는 고객 데이터 격리 루트. GitHub installation은 workspace 귀속. 하위 엔티티 간 참조는 `(project_id,id)` 복합 FK 사용. `workspace_members`는 MVP에 불필요하므로 생성하지 않으며 v3에서 owner를 membership으로 마이그레이션. project에 repo 단일 컬럼을 유지하되 v3에 `project_repositories`로 이행 가능하도록 불변 repo ID와 내부 UUID를 구분. 결제 테이블 미포함. 아래 SQL은 **새 빈 DB 기준 마이그레이션 초안**이며 운영 DB 변환 스크립트는 아님. 배포 전 Alembic + 실제 PG16에서 적용/롤백/제약 테스트 필수.

- 이 ERD는 43개 테이블 중 일부만 그린다. 누락 목록은 §9-1 참조.
- DB는 업무 상태 및 작업 원장 진실의 원천이고 Redis는 유실될 수 있는 실행 가속 계층이다(PRD §3.1 L126). 지속성·외부 작업 공통 규약 → `docs/00_common.md` §3.
- `updated_at`은 DB trigger(가변 테이블) 또는 명시적 트랜잭션 값, 불변 이벤트는 `created_at`/`signed_at`만 둔다(PRD §4.3 L212). 상태 전이 총칙·멱등·expected_version → `docs/00_common.md` §4.

## §2 테이블 소유 문서 색인 (43개)

- 줄 번호는 PRD 실제 줄이다. "CREATE TABLE 범위"는 `CREATE TABLE` 줄부터 닫는 `);` 줄까지(스크립트로 산출, PRD L377~L986에서 43개 확인).
- "딸린 문장"은 그 테이블 전용 `CREATE INDEX`/`CREATE UNIQUE INDEX`/`CREATE TRIGGER`/`ALTER TABLE`이며 테이블 소유 문서에 둔다(공통 계약 §2). 여러 테이블에 걸친 `DO $$` 루프 trigger 생성은 이 문서 §4에 둔다.
- PRD DDL의 테이블 집합은 공통 계약 §4.2 배정표 43개와 정확히 일치한다(추가·누락 없음).

| # | 테이블 | CREATE TABLE 범위 | 딸린 문장 | 이 문서 §4의 공통 trigger 적용 | 소유 문서 |
|---|---|---|---|---|---|
| 1 | users | L377~L384 | — | — | `docs/10_auth_tenant.md` §2 |
| 2 | beta_allowlist | L385~L387 | — | — | `docs/10_auth_tenant.md` §2 |
| 3 | workspaces | L389~L396 | — | touch_updated_at | `docs/10_auth_tenant.md` §2 |
| 4 | dev_sessions | L397~L406 | — | — | `docs/10_auth_tenant.md` §2 |
| 5 | oauth_attempts | L407~L419 | — | — | `docs/10_auth_tenant.md` §2 |
| 6 | github_installations | L420~L430 | — | touch_updated_at | `docs/20_github_project_baseline.md` §2 |
| 7 | projects | L431~L461 | L462~L463 `uq_workspace_active_project`, L464~L465 `uq_repo_active_project`, L466 `ix_projects_workspace` | touch_updated_at | `docs/20_github_project_baseline.md` §2 |
| 8 | portal_tokens | L468~L479 | L480 `uq_portal_current` | — | `docs/10_auth_tenant.md` §2 |
| 9 | portal_sessions | L481~L493 | — | — | `docs/10_auth_tenant.md` §2 |
| 10 | response_slots | L494~L500 | — | — | `docs/30_focus_briefing.md` §2 |
| 11 | focus_sessions | L501~L513 | L514 `ix_focus_active` | — | `docs/30_focus_briefing.md` §2 |
| 12 | milestones | L516~L531 | — | touch_updated_at | `docs/20_github_project_baseline.md` §2 |
| 13 | github_items | L532~L556 | L557 `ix_gh_items` | touch_updated_at | `docs/20_github_project_baseline.md` §2 |
| 14 | github_item_events | L558~L568 | L569 `ix_item_events_period` | — | `docs/20_github_project_baseline.md` §2 |
| 15 | baselines | L570~L586 | L587 `uq_baseline_current`, L588 `uq_baseline_draft`, L1040 `protect_baseline` | — | `docs/20_github_project_baseline.md` §2 |
| 16 | baseline_items | L589~L601 | L1088 `protect_baseline_items` | — | `docs/20_github_project_baseline.md` §2 |
| 17 | briefings | L602~L622 | L623 `uq_open_briefing`, L624 `ix_briefing_public`, L1041 `protect_briefing` | touch_updated_at | `docs/30_focus_briefing.md` §2 |
| 18 | briefing_sources | L625~L636 | L1089 `protect_briefing_sources` | — | `docs/30_focus_briefing.md` §2 |
| 19 | briefing_withdrawals | L637~L644 | — | immutable_row | `docs/30_focus_briefing.md` §2 |
| 20 | briefing_share_events | L645~L652 | — | immutable_row | `docs/30_focus_briefing.md` §2 |
| 21 | assets | L654~L672 | L805 `fk_asset_review`(ALTER TABLE), L1060 `protect_ready_asset` | — | `docs/60_files_jobs_webhook.md` §2 |
| 22 | client_requests | L673~L692 | L693 `ix_request_inbox`, L1099 `protect_request_content` | touch_updated_at | `docs/40_request_scope.md` §2 |
| 23 | request_grants | L694~L703 | — | — | `docs/40_request_scope.md` §2 |
| 24 | request_attachments | L704~L711 | — | — | `docs/40_request_scope.md` §2 |
| 25 | request_items | L712~L732 | — | touch_updated_at | `docs/40_request_scope.md` §2 |
| 26 | scope_decisions | L733~L749 | — | immutable_row | `docs/40_request_scope.md` §2 |
| 27 | revision_ledger | L750~L757 | — | immutable_row | `docs/40_request_scope.md` §2 |
| 28 | request_messages | L758~L767 | — | immutable_row | `docs/40_request_scope.md` §2 |
| 29 | issue_operations | L768~L784 | — | touch_updated_at | `docs/40_request_scope.md` §2 |
| 30 | review_versions | L786~L803 | L804 `uq_review_open`, L1025 `protect_review` | — | `docs/50_review_signoff.md` §2 |
| 31 | otp_challenges | L806~L823 | — | — | `docs/50_review_signoff.md` §2 |
| 32 | review_events | L824~L838 | — | immutable_row | `docs/50_review_signoff.md` §2 |
| 33 | signoffs | L839~L862 | — | immutable_row | `docs/50_review_signoff.md` §2 |
| 34 | signoff_notes | L863~L871 | — | immutable_row | `docs/50_review_signoff.md` §2 |
| 35 | pdf_artifacts | L872~L888 | L889 `uq_pdf_inflight`, L1042 `protect_pdf` | touch_updated_at | `docs/50_review_signoff.md` §2 |
| 36 | download_grants | L890~L900 | — | — | `docs/50_review_signoff.md` §2 |
| 37 | webhook_inbox | L902~L911 | — | — | `docs/60_files_jobs_webhook.md` §2 |
| 38 | jobs | L912~L927 | L928 `ix_jobs_due` | touch_updated_at | `docs/60_files_jobs_webhook.md` §2 |
| 39 | otp_mail_secrets | L929~L934 | — | — | `docs/50_review_signoff.md` §2 |
| 40 | ai_runs | L935~L950 | L951 `ix_ai_usage` | — | `docs/70_ai_pipeline.md` §2 |
| 41 | idempotency_records | L952~L964 | — | — | `docs/00_common.md` §4 |
| 42 | audit_logs | L965~L977 | L978 `ix_audit_project_time` | immutable_row | `docs/90_security_privacy_ops.md` §2 |
| 43 | product_events | L979~L986 | — | — | `docs/90_security_privacy_ops.md` §2 |

`updated_at` 컬럼을 가진 테이블 11개(workspaces, github_installations, projects, milestones, github_items, briefings, client_requests, request_items, issue_operations, pdf_artifacts, jobs)는 L992~L993의 touch 대상 목록과 정확히 일치한다(스크립트 확인). `row_version` 컬럼 보유 테이블은 projects, milestones, github_items, request_items 4개이며 증가는 애플리케이션이 별도 강제한다(PRD L988, L1123).

## §3 DOMAIN

PRD §6.2 원문(L374~L375):

```sql
CREATE DOMAIN sha256_hex AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE DOMAIN nonempty_text AS text CHECK (length(btrim(VALUE)) > 0);
```

- `sha256_hex`: 소문자 hex 64자. 토큰·세션·receipt·state 해시, OTP HMAC, 스냅샷·payload·파일 digest 컬럼에 쓰인다(PRD L400, L409~L410, L471, L485, L663, L684, L698, L795, L813, L849~L850, L852, L880, L956).
- `nonempty_text`: 공백 제거 후 길이 > 0(PRD L375).

## §4 trigger 함수

공통 계약 §2에 따라 trigger 함수 정의와 여러 테이블에 걸친 `DO $$` 루프는 이 절에 두고, 단일 테이블 전용 `CREATE TRIGGER` 문은 각 테이블 소유 문서 §2에 둔다(아래 "적용 테이블"에 줄 번호와 소유 문서 표기).

### §4.1 touch_updated_at

PRD 원문(L988~L996):

```sql
-- 가변 데이터 갱신 시각. 애플리케이션의 row_version 증가는 별도 강제.
CREATE FUNCTION touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at := clock_timestamp(); RETURN NEW; END $$;
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['workspaces','github_installations','projects','milestones','github_items',
    'briefings','client_requests','request_items','issue_operations','pdf_artifacts','jobs'] LOOP
    EXECUTE format('CREATE TRIGGER touch_updated_at BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION touch_updated_at()',t);
  END LOOP;
END $$;
```

적용 테이블(trigger 이름 `touch_updated_at`, BEFORE UPDATE, L992~L994): workspaces(10), github_installations(20), projects(20), milestones(20), github_items(20), briefings(30), client_requests(40), request_items(40), issue_operations(40), pdf_artifacts(50), jobs(60). 괄호는 소유 문서 번호.

### §4.2 forbid_evidence_mutation

PRD 원문(L1002~L1012):

```sql
CREATE FUNCTION forbid_evidence_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='DELETE' AND pg_has_role(current_user,'qb_retention','MEMBER') THEN RETURN OLD; END IF;
  RAISE EXCEPTION 'immutable evidence: %', TG_TABLE_NAME USING ERRCODE='23514';
END $$;
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['signoffs','signoff_notes','review_events','scope_decisions','revision_ledger',
    'request_messages','briefing_withdrawals','briefing_share_events','audit_logs'] LOOP
    EXECUTE format('CREATE TRIGGER immutable_row BEFORE UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION forbid_evidence_mutation()',t);
  END LOOP;
END $$;
```

적용 테이블(trigger 이름 `immutable_row`, BEFORE UPDATE OR DELETE, L1008~L1010): signoffs(50), signoff_notes(50), review_events(50), scope_decisions(40), revision_ledger(40), request_messages(40), briefing_withdrawals(30), briefing_share_events(30), audit_logs(90).
동작: UPDATE는 항상 거부, DELETE는 `qb_retention` 멤버만 허용, 거부 시 SQLSTATE `23514`(L1004~L1005).

### §4.3 protect_review_version

PRD 원문(L1013~L1024):

```sql
CREATE FUNCTION protect_review_version() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='DELETE' THEN
    IF pg_has_role(current_user,'qb_retention','MEMBER') THEN RETURN OLD; END IF;
    RAISE EXCEPTION 'review version cannot be deleted';
  END IF;
  IF OLD.status<>'READY_FOR_REVIEW' OR NEW.status NOT IN ('CHANGES_REQUESTED','WITHDRAWN','APPROVED')
     OR (to_jsonb(NEW)-ARRAY['status','closed_at']) IS DISTINCT FROM (to_jsonb(OLD)-ARRAY['status','closed_at']) THEN
    RAISE EXCEPTION 'review snapshot is frozen';
  END IF;
  RETURN NEW;
END $$;
```

적용 테이블: review_versions — `CREATE TRIGGER protect_review`(L1025) → `docs/50_review_signoff.md` §2.
동작: DELETE는 `qb_retention` 멤버만, UPDATE는 READY_FOR_REVIEW → CHANGES_REQUESTED/WITHDRAWN/APPROVED 전이이면서 `status`·`closed_at` 외 컬럼 불변일 때만 허용(L1015~L1022).

### §4.4 protect_frozen_record

PRD 원문(L1026~L1039):

```sql
CREATE FUNCTION protect_frozen_record() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE frozen boolean;
BEGIN
  IF TG_TABLE_NAME='baselines' THEN frozen:=OLD.status<>'DRAFT';
    IF TG_OP='UPDATE' AND OLD.status='CONFIRMED' AND NEW.status='SUPERSEDED'
      AND (to_jsonb(NEW)-'status')=(to_jsonb(OLD)-'status') THEN RETURN NEW; END IF;
  ELSIF TG_TABLE_NAME='briefings' THEN frozen:=OLD.status<>'DRAFT';
  ELSE frozen:=OLD.status='READY'; END IF;
  IF frozen THEN
    IF TG_OP='DELETE' AND pg_has_role(current_user,'qb_retention','MEMBER') THEN RETURN OLD; END IF;
    RAISE EXCEPTION 'frozen record: %',TG_TABLE_NAME;
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
```

적용 테이블:
- baselines — `protect_baseline`(L1040) → `docs/20_github_project_baseline.md` §2. DRAFT가 아니면 동결, 단 CONFIRMED→SUPERSEDED이면서 `status` 외 불변이면 허용(L1029~L1031).
- briefings — `protect_briefing`(L1041) → `docs/30_focus_briefing.md` §2. DRAFT가 아니면 동결(L1032).
- pdf_artifacts — `protect_pdf`(L1042) → `docs/50_review_signoff.md` §2. `status='READY'`이면 동결(L1033).
- 동결 행의 DELETE는 `qb_retention` 멤버만 허용(L1035).

### §4.5 protect_ready_asset_record

PRD 원문(L1043~L1059, L1061~L1062; L1060 `CREATE TRIGGER protect_ready_asset`은 단일 소유 원칙에 따라 `docs/60_files_jobs_webhook.md` §2에만 둔다):

```sql
CREATE FUNCTION protect_ready_asset_record() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='DELETE' AND pg_has_role(current_user,'qb_cleanup','MEMBER') THEN
    IF OLD.status='READY' AND OLD.kind='ATTACHMENT'
       AND NOT EXISTS (SELECT 1 FROM request_attachments WHERE asset_id=OLD.id)
       AND NOT EXISTS (SELECT 1 FROM signoffs WHERE signature_asset_id=OLD.id)
       AND NOT EXISTS (SELECT 1 FROM pdf_artifacts WHERE asset_id=OLD.id) THEN
      RETURN OLD;
    END IF;
    RAISE EXCEPTION 'attachment cleanup forbidden';
  END IF;
  IF OLD.status='READY' THEN
    IF TG_OP='DELETE' AND pg_has_role(current_user,'qb_retention','MEMBER') THEN RETURN OLD; END IF;
    RAISE EXCEPTION 'frozen record: %',TG_TABLE_NAME;
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
-- 일반 앱은 READY 삭제 불가. 첨부 정리 worker(qb_cleanup)는 TTL 및 도메인 미참조 확인 후
-- READY ATTACHMENT만 삭제 가능. SIGNATURE/PDF READY 파일 및 증빙 파기는 qb_retention 전용.
```

적용 테이블: assets — `protect_ready_asset`(L1060) → `docs/60_files_jobs_webhook.md` §2.
동작: `qb_cleanup` 멤버의 DELETE는 READY ATTACHMENT이면서 request_attachments·signoffs·pdf_artifacts 어디에서도 참조되지 않을 때만 허용, 그 밖은 `attachment cleanup forbidden`(L1045~L1053). READY 행은 UPDATE 불가, DELETE는 `qb_retention` 멤버만(L1054~L1057).

### §4.6 protect_frozen_child

PRD 원문(L1064~L1087):

```sql
CREATE FUNCTION protect_frozen_child() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE parent_status text; old_parent uuid; new_parent uuid;
BEGIN
  IF TG_TABLE_NAME='baseline_items' THEN
    IF TG_OP<>'INSERT' THEN old_parent:=OLD.baseline_id; END IF;
    IF TG_OP<>'DELETE' THEN new_parent:=NEW.baseline_id; END IF;
    IF old_parent IS NOT NULL THEN SELECT status INTO parent_status FROM baselines WHERE id=old_parent FOR UPDATE;
      IF parent_status<>'DRAFT' AND NOT (TG_OP='DELETE' AND pg_has_role(current_user,'qb_retention','MEMBER')) THEN RAISE EXCEPTION 'frozen baseline item'; END IF;
    END IF;
    IF new_parent IS NOT NULL THEN SELECT status INTO parent_status FROM baselines WHERE id=new_parent FOR UPDATE;
      IF parent_status<>'DRAFT' THEN RAISE EXCEPTION 'frozen baseline item'; END IF;
    END IF;
  ELSE
    IF TG_OP<>'INSERT' THEN old_parent:=OLD.briefing_id; END IF;
    IF TG_OP<>'DELETE' THEN new_parent:=NEW.briefing_id; END IF;
    IF old_parent IS NOT NULL THEN SELECT status INTO parent_status FROM briefings WHERE id=old_parent FOR UPDATE;
      IF parent_status<>'DRAFT' AND NOT (TG_OP='DELETE' AND pg_has_role(current_user,'qb_retention','MEMBER')) THEN RAISE EXCEPTION 'frozen briefing source'; END IF;
    END IF;
    IF new_parent IS NOT NULL THEN SELECT status INTO parent_status FROM briefings WHERE id=new_parent FOR UPDATE;
      IF parent_status<>'DRAFT' THEN RAISE EXCEPTION 'frozen briefing source'; END IF;
    END IF;
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
```

적용 테이블:
- baseline_items — `protect_baseline_items`(L1088, BEFORE INSERT OR UPDATE OR DELETE) → `docs/20_github_project_baseline.md` §2. 부모 baselines가 DRAFT일 때만 변경 허용(부모 행 `FOR UPDATE`), 동결 부모의 DELETE는 `qb_retention`만(L1067~L1075).
- briefing_sources — `protect_briefing_sources`(L1089) → `docs/30_focus_briefing.md` §2. 부모 briefings 기준 동일 규칙(L1076~L1085).

### §4.7 protect_submitted_request

PRD 원문(L1090~L1098):

```sql
CREATE FUNCTION protect_submitted_request() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.submitted_at IS NOT NULL AND
      (NEW.raw_message,NEW.answer,NEW.intake_questions,NEW.submitted_at,NEW.project_id,NEW.source,NEW.requester_name)
      IS DISTINCT FROM
      (OLD.raw_message,OLD.answer,OLD.intake_questions,OLD.submitted_at,OLD.project_id,OLD.source,OLD.requester_name)
  THEN RAISE EXCEPTION 'submitted request content is frozen'; END IF;
  RETURN NEW;
END $$;
```

적용 테이블: client_requests — `protect_request_content`(L1099, BEFORE UPDATE) → `docs/40_request_scope.md` §2.
동작: `submitted_at`이 설정된 뒤 `raw_message, answer, intake_questions, submitted_at, project_id, source, requester_name` 변경 거부(L1092~L1096).

## §5 DB role·GRANT

PRD §6.2에는 `CREATE ROLE`/`GRANT` 문이 없고 아래 주석만 있다. 원문(L998~L1001):

```sql
-- 앱 DB role은 테이블 owner/슈퍼유저가 아니다. qb_retention과 qb_cleanup은 별도 NOLOGIN role.
-- qb_retention은 승인된 파기 전용 계정에만, qb_cleanup은 첨부 정리 worker 계정에만 부여.
-- 일반 앱/워커에는 membership 금지. role 생성 및 GRANT는 별도 인프라 마이그레이션으로 실행.
-- 테스트 DB 포함 Alembic 업그레이드 전에 두 role을 사전 생성한다.
```

PRD §6.3 관련 규칙(L1104 원문 발췌):

> 앱 역할에 TRUNCATE/DDL/role 변경 권한 금지, 불변 테이블은 INSERT/SELECT만 GRANT. `qb_retention`·`qb_cleanup` 사전 생성 및 보존/첨부 정리 프로세스 검증. `qb_cleanup`에는 첨부 정리용 권한만 부여하고 증빙 삭제권을 부여하지 않는다. 테스트 DB 준비 시 Alembic 업그레이드 전 NOLOGIN role 생성, role 부재 오류와 불변 예외를 구분해 테스트한다.

정리:

| role | 성격 | 부여 대상 | 허용 | 근거 |
|---|---|---|---|---|
| 앱 DB role(일반 앱/워커) | 테이블 owner·슈퍼유저 아님 | API·worker | 불변 테이블은 INSERT/SELECT만; TRUNCATE/DDL/role 변경 금지; `qb_retention`·`qb_cleanup` membership 금지 | L998, L1000, L1104 |
| `qb_retention` | NOLOGIN | 승인된 파기 전용 계정 | 증빙·동결 행 및 READY SIGNATURE/PDF asset 삭제(각 trigger의 DELETE 예외). 임의 UPDATE 금지 | L998~L999, L1004, L1016, L1035, L1055, L1062, L1433 |
| `qb_cleanup` | NOLOGIN | 첨부 정리 worker 계정 | 미참조 READY ATTACHMENT 삭제만, 증빙 삭제권 없음 | L998~L999, L1045~L1053, L1061~L1062, L1104 |

- role 생성 및 GRANT는 앱 Alembic이 아닌 별도 인프라 마이그레이션으로 실행하고, 테스트 DB 포함 Alembic 업그레이드 전에 두 role을 사전 생성한다(L1000~L1001, L1104).
- 구체 GRANT 문(테이블별 권한 목록)은 `미정(PRD 근거 없음)` → §9-6.

## §6 트랜잭션 TX01~TX14

PRD §6.3 표(L1106~L1121) 원문 기준. "소유 문서"는 해당 TX를 구현 규칙으로 상세화하는 도메인 문서이며, 이 절은 원문과 소유만 고정한다.

| TX | 락 / 트랜잭션 규칙 (PRD 원문) | 적용 (PRD 원문) | 소유 문서 | 관련 문서 |
|---|---|---|---|---|
| TX01 | workspace row → project row → domain row 순서. owner·installation·repo·status 재검증; 활성화와 baseline 확정·token 발행 원자 처리 (L1108) | 프로젝트 생성/활성화·연동 | `docs/20_github_project_baseline.md` | token 발행 → `docs/10_auth_tenant.md` |
| TX02 | project lock, 이전 token 폐기·session/OTP revoke, 새 암호문/hash insert. 유효한 token이 하나만 남음 (L1109) | 링크 회전/폐기 | `docs/10_auth_tenant.md` | OTP challenge → `docs/50_review_signoff.md` |
| TX03 | project lock; 현재 확정 baseline supersede→새 CONFIRMED; child는 DRAFT에서만 변경; Issue kind만 선택, 근거/공개 여부 검증, 수정 원장 합계 <= 새 한도 (L1110) | 계약 기준선 확정 | `docs/20_github_project_baseline.md` | 수정 원장 → `docs/40_request_scope.md` |
| TX04 | project lock; 슬롯 최대 14, (요일, 시각) 중복 거부; briefing_days 중복 거부(조용한 정렬·중복 제거 금지); 휴무 기간과 다음 확인 시각 계산은 §5.2; 집중 세션 활성 여부 확인 및 이전 종료 (L1111) | 집중 설정 | `docs/30_focus_briefing.md` | briefing_days(PATCH P) → `docs/20_github_project_baseline.md` |
| TX05 | project lock→briefing row; 일반 브리핑 period monotonic, 열린 초안 제약(수동/정정 생성 409), source/current visibility, event_id와 item/version 일치 및 expected revision 검증; frozen 내용 생성, 일반/수동 발행 watermark 전진·정정 watermark 불변 (L1112) | 브리핑 | `docs/30_focus_briefing.md` | — |
| TX06 | project lock→request row; portal grant/session 및 첨부 uploader/종류/READY/최대 3 검사. INTAKING에서만 답변/첨부 변경, 제출 후 attachment insert/update/delete 금지(보존 파기 제외), AI 결과 조건부 반영 (L1113) | 접수·분석 | `docs/40_request_scope.md` | 첨부 asset → `docs/60_files_jobs_webhook.md`, AI → `docs/70_ai_pipeline.md` |
| TX07 | project lock→request_item; 판정 baseline이 현재 확정인지, 근거 ID가 해당 기준선에 있는지 검증. 결정과 ledger delta=새 units−직전 units 함께 저장, 0<=SUM<=한도, 다른 프로젝트 item 참조 거부. 확정 항목 삭제 금지 (L1114) | 판정·회신 | `docs/40_request_scope.md` | — |
| TX08 | project lock→item→operation; 최신 판정·연결 검증, 외부 호출은 commit 후. lease fencing, UNKNOWN 재대사. 작업 중인 항목 판정 정정/종료 금지 (L1115) | Issue 등록 | `docs/40_request_scope.md` | lease → `docs/60_files_jobs_webhook.md` |
| TX09 | project lock→milestone→review; version 증가·이전 READY 철회(`review_events.owner_id`=새 검수 요청 Owner, `reason`="새 검수 버전 요청으로 자동 철회")·OTP revoke, 공개 항목/현재 기준선/이메일 검증, 마일스톤 고객용 제목·설명 및 등록된 동의 버전 전문 동결, canonical hash 작성 (L1116) | 검수 요청 | `docs/50_review_signoff.md` | — |
| TX10 | project lock→review→challenge; ACTIVE project/state/hash/인증 검증 및 정확한 attempts 차감(잘못된 OTP도 별도 commit); signature asset의 project/session/review/kind/digest 일치, 단일 승인 또는 반려 이벤트·PDF job insert; 승인 시각 한 번 생성. OTP가 틀리면 signoff 없음 (L1117) | 검수 승인·반려 | `docs/50_review_signoff.md` | PDF job → `docs/60_files_jobs_webhook.md` |
| TX11 | project lock→review→challenge; APPROVED 확인, 당시 이메일과 DOWNLOAD purpose, session 바인딩; download grant 발급. signoff→review와 challenge→review 일치 검증. 서명 asset은 uploader·review·kind 일치 (L1118) | 증빙 조회 | `docs/50_review_signoff.md` | 예외(L1271) → §9-8 |
| TX12 | job lock+lease_token; domain version 검사; PDF READY asset 생성 후 signoff와 동일 scope 검증; READY artifact 보호; 재시도는 같은 template version; FAILED는 같은 행·generation, READY 무결성 사고 재생성만 새 generation (L1119) | 파일/PDF | `docs/60_files_jobs_webhook.md` | PDF artifact 상태 → `docs/50_review_signoff.md` |
| TX13 | workspace lock; AI 일/월 budget·요청 수·동시성 예약(§8.3 전역 advisory lock 선행); ai_runs job/project 일치, 실패/UNKNOWN 포함 비용 기록; 중복 호출 방지 (L1120) | AI 원가 | `docs/70_ai_pipeline.md` | 한도 수치 → `docs/00_common.md` §7 |
| TX14 | 프로젝트 종료 시 진행 중 접수·READY review·미확정 Issue operation·미처리 작업 확인, 정리 후 상태 전이. DRAFT 폐기는 DISCARDED 전이만 수행(물리 삭제 금지, completed_at NULL). 파일/증빙 법적 보존·정리와 충돌하지 않도록 project lock (L1121) | 종료/삭제 | `docs/20_github_project_baseline.md` | 보존·파기 → `docs/90_security_privacy_ops.md` |

락 순서 공통: workspace → project → 도메인 행(TX01, L1108). AI 예산은 전역 advisory lock → workspace lock 순서(TX13 L1120, PRD §8.3 L1333).

## §7 §6.3의 기타 권한·필수 규약

PRD §6.3 본문(L1104, L1123)의 규칙을 항목으로 나눈다(문장은 원문).

1. DDL의 FK/unique/check만으로 모든 정책이 성립하는 것은 아니다. 다음을 service layer 및 integration test에서 강제한다(L1104).
2. SQLAlchemy 모든 변경 경로는 동일 서비스 사용(L1104).
3. RLS는 추가 방어층 권장: MVP는 복합 FK+스코프 repository+DB role 분리+교차 테넌트 테스트 필수; RLS 미구현 시 이를 DB 수준 전체 조회 격리라고 주장하지 않는다(L1104).
4. 모든 FK 경로·작성자·asset kind·JSON schema는 Pydantic과 service에서 검증(L1123).
5. 일반 앱 role은 임의 project_id를 바인딩할 수 없도록 인증 컨텍스트에서 scope를 생성한다(L1123). 스코프 조회 규칙 → `docs/10_auth_tenant.md` §3.
6. `row_version`이 있는 엔티티는 milestones 포함 갱신 시 +1(L1123).
7. `briefing_days` 중복은 서비스에서 거부(422/400)(L1123) → `docs/20_github_project_baseline.md`(PATCH P), TX04.
8. DDL 내 touch trigger와 불변 트리거는 실제 PostgreSQL에서 순서/권한 테스트 필수(L1123).
9. 고객 제출·접수·OTP 발급 등 멱등 결과에 비밀 반환이 필요한 경우 암호화된 단기 결과를 보관하거나 최초 응답 유실 시 기존 session grant로 receipt 재발급(이전 receipt 폐기)한다(L1123) → `docs/00_common.md` §4.
10. 멱등 레코드 24h, 승인 및 Issue operation의 도메인 고유 제약은 영구(보존 기간 내)(L1123).
11. role 관련 규칙(앱 역할 권한 금지, 불변 테이블 INSERT/SELECT만, role 사전 생성·테스트)은 §5.

## §8 마이그레이션 전략

- §6.2 SQL은 새 빈 DB 기준 마이그레이션 초안이며 운영 DB 변환 스크립트가 아니다. 배포 전 Alembic + 실제 PG16에서 적용/롤백/제약 테스트 필수(L369).
- role 생성 및 GRANT는 별도 인프라 마이그레이션으로 실행하고, 테스트 DB 포함 Alembic 업그레이드 전에 `qb_retention`·`qb_cleanup`을 사전 생성한다(L1000~L1001, L1104).
- 다음 개발 산출물: §6 기준 Alembic migration 및 실제 PG16 제약 테스트(L1620).
- CI에 migration test 포함, 배포는 확장→데이터 마이그레이션→호환 확인→축소, rollback/runbook 및 DB migration lock(L1437).
- 검증: T20 실제 PG16 migration/rollback, 감사/보존/첨부 정리 role 사전 생성 및 권한 검증(L1480). Week 1 완료 조건 "실제 PG16 migration/rollback"(L1449). 출시 게이트 "DDL 적용/rollback 및 복구 리허설"(L1483).
- 초기 정책값 변경 시 관련 PRD·DDL·API·테스트를 동시에 개정한다(L1618). 이 문서의 정적 검토를 실행 검증으로 오인하지 않는다(L1617).
- v2 결제 엔티티는 v1 DDL에 생성하지 않는다(L1502). `workspace_members`는 MVP에 생성하지 않는다(L369).
- Alembic revision 분할 단위·순서, 다운그레이드 범위는 `미정(PRD 근거 없음)` → §9-7.

## §9 미결·PRD 불명확

1. PRD L344~L367 vs L377~L986: ERD에 43개 중 20개 테이블만 있다. 누락 23개: beta_allowlist, dev_sessions, oauth_attempts, response_slots, github_item_events, briefing_sources, briefing_withdrawals, briefing_share_events, assets, request_grants, request_attachments, revision_ledger, otp_challenges, review_events, signoff_notes, download_grants, webhook_inbox, jobs, otp_mail_secrets, ai_runs, idempotency_records, audit_logs, product_events. ERD는 참고용으로만 보고 DDL을 기준으로 한다(결정 필요). (OI-041)
2. PRD L369 "하위 엔티티 간 참조는 `(project_id,id)` 복합 FK" vs L930·L938·L914·L981: `otp_mail_secrets.challenge_id`(L930)와 `ai_runs.job_id`(L938)는 단일 컬럼 FK이고 `otp_mail_secrets`에는 project_id가 없다. `jobs.project_id`는 NULL 허용(L914). 서비스 scope 검증(TX13 "ai_runs job/project 일치", L1120)으로 보완하는지 확인 필요. (OI-042)
3. PRD L1004~L1005 vs L1017·L1021·L1036·L1052·L1056·L1071·L1096: `forbid_evidence_mutation`만 `ERRCODE='23514'`을 지정하고 나머지 보호 함수는 기본 SQLSTATE(P0001)로 RAISE한다. L1104 "role 부재 오류와 불변 예외를 구분해 테스트"를 위한 오류 코드 기준이 함수마다 다르다. (OI-043)
4. PRD L1045~L1053 vs L164·L1425: `qb_cleanup` 멤버가 DELETE하면 READY ATTACHMENT 외(STAGED/FAILED 포함)는 모두 `attachment cleanup forbidden`으로 거부된다. 반면 "실패·중단 파일 24h 내 정리"(L164)와 미완료 접수 첨부 정리(L1425)의 STAGED/FAILED 행 삭제 주체 role이 정해지지 않았다(일반 앱 role로 삭제하는지 결정 필요). (OI-007)
5. PRD L1429 vs L1004·L998~L999: audit_logs는 `immutable_row` 대상이라 DELETE가 `qb_retention` 멤버에게만 허용되는데, "보안 로그 90일" 일상 정리를 승인된 파기 전용 계정이 수행하는지 불명확. (OI-008)
6. PRD L1000 vs L1104: 테이블별 GRANT 목록(어느 테이블이 "불변 테이블"로 INSERT/SELECT만인지 — trigger 대상 9개 + review_versions? pdf_artifacts?)과 `qb_cleanup`에 부여할 구체 권한은 `미정(PRD 근거 없음)`. (OI-044)
7. PRD L1620: Alembic revision 분할·순서·downgrade 범위, role 사전 생성 스크립트 위치는 `미정(PRD 근거 없음)`. (OI-045)
8. PRD L1118 vs L1271: TX11은 "DOWNLOAD purpose" challenge를 요구하나 L1271은 최초 승인 직후 APPROVE challenge 기반 DOWNLOAD grant를 허용하고 "§6.3 TX11에 이 예외를 적용"한다고 한다. TX11 원문 표에는 예외가 반영되어 있지 않다(상세 → `docs/50_review_signoff.md` §6). (OI-006)
9. PRD L285 vs L754·L1114: 본문은 ledger "delta +1/-1"이라 하나 DDL은 `delta IN (-1,0,1)`이고 TX07은 "delta=새 units−직전 units"(0 가능)이다. decision_id UNIQUE(L753)로 결정마다 행을 남기는지(0 행 포함) 확인 필요(상세 → `docs/40_request_scope.md` §6). (OI-005)
10. PRD L1104 "불변 테이블은 INSERT/SELECT만 GRANT" vs L1104 "SQLAlchemy 모든 변경 경로는 동일 서비스" — 불변 테이블 범위가 trigger 대상 목록(L1008~L1009)과 같은지 명시되지 않았다(6번과 연결). (OI-044)
11. PRD L1123 "`row_version`이 있는 엔티티는 milestones 포함 갱신 시 +1": `workspaces`에는 row_version이 없는데 PATCH `W`(L1160)의 동시성 제어 방식이 정해지지 않았다(→ `docs/10_auth_tenant.md` §6). (OI-040)
12. 공통 계약 §2는 "테이블에 딸린 CREATE TRIGGER는 테이블 소유 문서"라고 정하나, PRD는 `touch_updated_at`·`immutable_row` trigger를 여러 테이블에 걸친 `DO $$` 루프(L991~L996, L1007~L1012)로 생성한다. 이 문서는 루프를 §4에 두고 각 테이블 소유 문서는 참조만 하도록 했다(head_agent 확인 필요). (OI-046)
