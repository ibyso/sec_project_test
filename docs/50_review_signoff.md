# 검수 버전·승인 증빙(M4)

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §0 D06(L24), §2.1 M4(L63), §2.2 검수(L75), §4.1(L178~L179), §4.2 검수 OTP(L194), §4.3 Review version·PDF artifact(L208~L209), §5.4(L305~L338), §6.2(L786~L900, L929~L934, L1013~L1025, L1042), §6.3 TX09~TX12(L1116~L1119), §7.5(L1232~L1243), §7.6(L1245~L1271 중 검수·증빙 행), §9.1(L1370, L1375, L1376), §11.1 T13~T15(L1473~L1475)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 범위
- 공개 마일스톤 단위 검수 요청 작성, 검수 버전 동결(snapshot·SHA-256), 이전 READY 버전 자동 철회, 동의 버전(`consent_version`) 동결 (PRD §5.4 L307~L308, §6.3 TX09 L1116).
- 승인자(Approver)의 검수 확인·이메일 OTP(APPROVE/DOWNLOAD) 흐름·서명(PNG 또는 접근성 대체 동의)·승인·반려 (PRD §5.4 L309~L310, §4.2 L194).
- 승인 증빙 불변 보호, 정정 기록(`signoff_notes`) (PRD §5.4 L311~L312).
- 증빙 PDF 비동기 생성·generation·재시도·signed URL, 다운로드 grant와 승인 직후 10분 예외 (PRD §5.4 L313, §7.6 L1271).
- M4 완료 기준: "고정 검수 버전, 반려·재검수, 이메일 OTP, 간편 서명, 불변 승인 기록·PDF / 중복 승인 방지, PDF 장애 후 복구, 양측 권한 조회" (PRD §2.1 L63).
- 제품 제약: 버전당 승인자 1명, 지정 이메일 확인, 서명 또는 접근성 대체 동의, 추가 변경은 신규 검수 버전으로 (PRD §2.2 L75).

### 1.2 모듈 경계 (참조)
- OTP 공통 규칙(6자리 CSPRNG, pepper HMAC, 10분·최대 5회 시도, 재발송 60초·시간당 3회 한도, 마스킹) → `docs/10_auth_tenant.md` §3. 이 문서는 검수 OTP의 목적·바인딩·소비 흐름만 다룬다 (계약 §4.1, PRD §4.2 L194).
- 포털 세션·토큰 회전 시 challenge 철회 → `docs/10_auth_tenant.md` §3 (PRD §4.2 L191).
- 서명 PNG·PDF 파일을 담는 `assets` 테이블, STAGED→READY 업로드 규약, jobs/outbox/lease/재시도 → `docs/60_files_jobs_webhook.md` §2·§3 (PRD §3.3 L160~L164).
- 마일스톤 고객용 제목·설명·`dev_status`·`client_visible` 관리 → `docs/20_github_project_baseline.md` §2·§3.
- 트리거 함수(`protect_review_version`, `forbid_evidence_mutation`, `protect_frozen_record`, `protect_ready_asset_record`)와 DB role(`qb_retention`·`qb_cleanup`) → `docs/02_db_core.md` §4·§5.
- 증빙 보존기간·파기 순서·legal hold → `docs/90_security_privacy_ops.md` §1·§2.
- 고객 문구 원칙(검수 문구 포함) → `docs/80_ui_common.md` §3.

### 1.3 용어
| 용어 | 뜻 | 근거 |
|---|---|---|
| 검수 버전(review version) | 마일스톤 검수 요청 시 동결한 snapshot과 SHA-256. 종결 후 불변, 재요청은 새 버전 | L208, L308 |
| `snapshot_hash` / `review_hash` | RFC 8785 JCS 호환 정규화 JSON의 SHA-256 소문자 hex | L308 |
| 승인 증빙(signoff) | 승인 payload + SHA-256, review_hash, 서명 digest, challenge ID, 검수 항목·동의 전문, 확인된 이메일, 승인 방법 | L310 |
| 정정 기록(signoff note) | 잘못된 승인에 대한 append-only 사유·작성자·시각 기록. 원본 취소 아님 | L311 |
| PDF artifact | 승인 기록의 사본 PDF. 승인 상태와 독립, generation 단위 | L209, L312~L313 |
| download grant | DOWNLOAD 목적 인증 후 해당 session의 10분 다운로드 권한 | L194, L1271 |
| `O` / `D` 권한 | `O`=지정 승인자 OTP, `D`=해당 signoff 다운로드 grant | L1247 |

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`review_versions` (PRD L786~L804)

```sql
CREATE TABLE review_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  milestone_id uuid NOT NULL,
  baseline_id uuid NOT NULL,
  version integer NOT NULL CHECK(version>0),
  status text NOT NULL DEFAULT 'READY_FOR_REVIEW' CHECK(status IN ('READY_FOR_REVIEW','CHANGES_REQUESTED','WITHDRAWN','APPROVED')),
  approver_email text NOT NULL,
  snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot)='object'),
  snapshot_hash sha256_hex NOT NULL,
  created_by uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  closed_at timestamptz,
  UNIQUE(project_id,id), UNIQUE(milestone_id,version),
  FOREIGN KEY(project_id,milestone_id) REFERENCES milestones(project_id,id),
  FOREIGN KEY(project_id,baseline_id) REFERENCES baselines(project_id,id),
  CHECK ((status='READY_FOR_REVIEW')=(closed_at IS NULL))
);
CREATE UNIQUE INDEX uq_review_open ON review_versions(milestone_id) WHERE status='READY_FOR_REVIEW';
```

`review_versions` 보호 트리거 (PRD L1025, 함수 정의 L1013~L1024 → `docs/02_db_core.md` §4)

```sql
CREATE TRIGGER protect_review BEFORE UPDATE OR DELETE ON review_versions FOR EACH ROW EXECUTE FUNCTION protect_review_version();
```

- PRD L805 `ALTER TABLE assets ADD CONSTRAINT fk_asset_review ...`는 `assets`(60 소유)에 대한 ALTER이므로 → `docs/60_files_jobs_webhook.md` §2. 소유 판단 모호 사항은 §6 참조.

`otp_challenges` (PRD L806~L823)

```sql
CREATE TABLE otp_challenges (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  review_id uuid NOT NULL,
  session_id uuid NOT NULL,
  purpose text NOT NULL CHECK(purpose IN ('APPROVE','DOWNLOAD')),
  email_snapshot text NOT NULL,
  code_hmac sha256_hex NOT NULL,
  attempts smallint NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 5),
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  consumed_at timestamptz,
  revoked_at timestamptz,
  UNIQUE(project_id,id), UNIQUE(project_id,review_id,id),
  FOREIGN KEY(project_id,review_id) REFERENCES review_versions(project_id,id),
  FOREIGN KEY(project_id,session_id) REFERENCES portal_sessions(project_id,id),
  CHECK(expires_at>created_at)
);
```

`review_events` (PRD L824~L838)

```sql
CREATE TABLE review_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  review_id uuid NOT NULL,
  kind text NOT NULL CHECK(kind IN ('WITHDRAWN','CHANGES_REQUESTED')),
  owner_id uuid REFERENCES users(id),
  challenge_id uuid,
  reason nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(review_id),
  FOREIGN KEY(project_id,review_id) REFERENCES review_versions(project_id,id),
  FOREIGN KEY(project_id,review_id,challenge_id) REFERENCES otp_challenges(project_id,review_id,id),
  CHECK((kind='WITHDRAWN' AND owner_id IS NOT NULL AND challenge_id IS NULL)
     OR (kind='CHANGES_REQUESTED' AND owner_id IS NULL AND challenge_id IS NOT NULL))
);
```

`signoffs` (PRD L839~L862)

```sql
CREATE TABLE signoffs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  review_id uuid NOT NULL UNIQUE,
  challenge_id uuid NOT NULL UNIQUE,
  signer_name nonempty_text NOT NULL CHECK(length(signer_name)<=100),
  signer_email text NOT NULL,
  signer_title text CHECK(length(signer_title)<=100),
  signature_method text NOT NULL CHECK(signature_method IN ('DRAWN','TYPED_CONSENT')),
  signature_asset_id uuid UNIQUE,
  signature_digest sha256_hex,
  review_hash sha256_hex NOT NULL,
  payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
  payload_hash sha256_hex NOT NULL,
  signer_ip inet NOT NULL,
  user_agent text NOT NULL CHECK(length(user_agent)<=512),
  signed_at timestamptz NOT NULL,
  UNIQUE(project_id,id),
  FOREIGN KEY(project_id,review_id) REFERENCES review_versions(project_id,id),
  FOREIGN KEY(project_id,review_id,challenge_id) REFERENCES otp_challenges(project_id,review_id,id),
  FOREIGN KEY(project_id,signature_asset_id) REFERENCES assets(project_id,id),
  CHECK((signature_method='DRAWN' AND signature_asset_id IS NOT NULL AND signature_digest IS NOT NULL)
     OR (signature_method='TYPED_CONSENT' AND signature_asset_id IS NULL AND signature_digest IS NULL))
);
```

`signoff_notes` (PRD L863~L871)

```sql
CREATE TABLE signoff_notes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  signoff_id uuid NOT NULL,
  owner_id uuid NOT NULL REFERENCES users(id),
  reason nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,signoff_id) REFERENCES signoffs(project_id,id)
);
```

`pdf_artifacts` (PRD L872~L889)

```sql
CREATE TABLE pdf_artifacts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  signoff_id uuid NOT NULL,
  generation integer NOT NULL CHECK(generation>0),
  status text NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','GENERATING','READY','FAILED')),
  template_version nonempty_text NOT NULL,
  asset_id uuid UNIQUE,
  pdf_hash sha256_hex,
  last_error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,id), UNIQUE(signoff_id,generation),
  FOREIGN KEY(project_id,signoff_id) REFERENCES signoffs(project_id,id),
  FOREIGN KEY(project_id,asset_id) REFERENCES assets(project_id,id),
  CHECK((status='READY')=(asset_id IS NOT NULL AND pdf_hash IS NOT NULL))
);
CREATE UNIQUE INDEX uq_pdf_inflight ON pdf_artifacts(signoff_id) WHERE status IN ('PENDING','GENERATING');
```

`pdf_artifacts` 보호 트리거 (PRD L1042, 함수 정의 L1026~L1039 → `docs/02_db_core.md` §4)

```sql
CREATE TRIGGER protect_pdf BEFORE UPDATE OR DELETE ON pdf_artifacts FOR EACH ROW EXECUTE FUNCTION protect_frozen_record();
```

`download_grants` (PRD L890~L900)

```sql
CREATE TABLE download_grants (
  project_id uuid NOT NULL,
  signoff_id uuid NOT NULL,
  session_id uuid NOT NULL,
  challenge_id uuid NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  PRIMARY KEY(signoff_id,session_id),
  FOREIGN KEY(project_id,signoff_id) REFERENCES signoffs(project_id,id),
  FOREIGN KEY(project_id,session_id) REFERENCES portal_sessions(project_id,id),
  FOREIGN KEY(project_id,challenge_id) REFERENCES otp_challenges(project_id,id)
);
```

`otp_mail_secrets` (PRD L929~L934)

```sql
CREATE TABLE otp_mail_secrets (
  challenge_id uuid PRIMARY KEY REFERENCES otp_challenges(id),
  encrypted_code bytea NOT NULL,
  kms_key_version text NOT NULL,
  expires_at timestamptz NOT NULL
);
```

- 불변 트리거 `immutable_row`(`signoffs`, `signoff_notes`, `review_events` 대상, PRD L1007~L1012) 및 `touch_updated_at`(`pdf_artifacts` 대상, PRD L991~L996)은 여러 테이블에 걸친 `DO` 블록이므로 → `docs/02_db_core.md` §4.

### 2.2 상태 enum·전이표

**review_versions.status** (PRD L208, L792, L1019)

| 현재 | 다음 | 조건·트리거 | 근거 |
|---|---|---|---|
| (생성) | READY_FOR_REVIEW | Owner 검수 요청, snapshot·hash 동결 | L308, L1116 |
| READY_FOR_REVIEW | CHANGES_REQUESTED | 승인자 반려(APPROVE OTP 인증) | L309, L1117 |
| READY_FOR_REVIEW | WITHDRAWN | Owner 철회 또는 새 버전 요청 시 자동 철회 | L311, L1116, L1239 |
| READY_FOR_REVIEW | APPROVED | 승인자 승인(TX10) | L310, L1117 |
| CHANGES_REQUESTED/WITHDRAWN/APPROVED | (없음) | 종결 버전 불변. DB 트리거가 READY_FOR_REVIEW 이외 상태에서의 변경과 `status`·`closed_at` 이외 컬럼 변경을 거부 | L208, L1019~L1021 |

- `closed_at`은 READY_FOR_REVIEW일 때만 NULL (L802). 마일스톤당 READY_FOR_REVIEW는 1개 (`uq_review_open`, L804).
- 동시 승인/반려는 한 전이만 성공 (L208).
- 마일스톤 표시 상태는 최신 review 기준: READY/CHANGES_REQUESTED/APPROVED, WITHDRAWN이면 Owner 수동 `dev_status`(PLANNED/IN_PROGRESS) 표시; 과거 승인 기록은 별도 확인 (L311). 마일스톤 컬럼 → `docs/20_github_project_baseline.md` §2.

**pdf_artifacts.status** (PRD L209, L877)

| 현재 | 다음 | 조건 | 근거 |
|---|---|---|---|
| (생성) | PENDING | 승인 트랜잭션에서 PDF job과 함께 insert | L310, L1117 |
| PENDING | GENERATING | worker claim | L209 |
| GENERATING | READY | 렌더·업로드·digest 성공, `asset_id`·`pdf_hash` 필수 | L209, L887 |
| GENERATING | FAILED | 렌더 실패 | L209 |
| FAILED | PENDING | Owner 재시도, **같은 행·같은 generation** | L209, L313, L1242 |
| READY | (불변) | 무결성 사고 재생성만 **새 generation 행** | L209, L313, L1033 |

- 진행 중(PENDING/GENERATING) artifact는 signoff당 1건 (`uq_pdf_inflight`, L889). READY 행은 `protect_frozen_record`로 UPDATE/DELETE 거부(`qb_retention` DELETE 제외) (L1033~L1036).
- PDF 재시도 최대 5회 (PRD §3.3 L163) → 공통 재시도 규약 `docs/60_files_jobs_webhook.md` §3.

**otp_challenges** (상태 컬럼 없음, 시각 컬럼으로 판정)
- 유효 = `consumed_at IS NULL AND revoked_at IS NULL AND now() < expires_at AND attempts < 5` (L814~L818; 수명·시도 수치 → `docs/10_auth_tenant.md` §3).
- `purpose` ∈ {APPROVE, DOWNLOAD} (L811). project/session/review/목적/이메일에 바인딩 (L194).
- 폐기 사유: 사용자 재발송(이전 challenge 무효화), 토큰 회전, 지정자 변경, 검수 철회 (L194, L191, L1116).

### 2.3 관련 트랜잭션
- TX09 검수 요청, TX10 검수 승인·반려, TX11 증빙 조회(download grant), TX12 파일/PDF → `docs/02_db_core.md` §6 (PRD L1116~L1119).

## §3 API

공통 규약(Idempotency-Key, CSRF·Origin, no-store, 시간 `+09:00`, 페이지네이션) 및 공통 오류(401 SESSION_REQUIRED/SESSION_EXPIRED, 403 FORBIDDEN/CSRF_INVALID, 404 NOT_FOUND, 409 IDEMPOTENCY_CONFLICT, 422 VALIDATION_ERROR)는 아래 표에서 생략한다 → `docs/00_common.md` §5·§6. 다른 테넌트·다른 프로젝트 객체는 404, 유효 주체의 금지 행위는 403 (PRD §4.1 L182). 포털(`/portal/...`) 엔드포인트는 유효한 portal session 필수 (L1247).

### 3.1 엔드포인트

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| POST | `/app/projects/{pid}/milestones/{mid}/reviews` | Owner | `public_item_ids`, `checklist[]`, `staging_url`, `build_id`, `approver_email`, `consent_version` | TX09: 공개 항목·현재 기준선·이메일 검증, 마일스톤 고객용 제목/설명 및 동의 전문 동결, version 증가, 기존 READY 자동 철회·OTP revoke, canonical hash 저장 (L307~L308, L1116, L1236) | 201 `{review_id,version,hash}` (L1236) | 422 미등록 `consent_version`(코드 미정, §6) (L307, L1236); ACTIVE 아님 거부(L200, HTTP·코드 미정 §6) |
| GET | `/app/projects/{pid}/milestones/{mid}/reviews` | Owner | — | 버전·상태·반려/철회 이력 조회 (L1237) | 200 | — |
| GET | `/app/projects/{pid}/reviews/{vid}` | Owner | — | frozen payload, 승인자, 상태, 증빙 ID (L1238) | 200 | — |
| POST | `/app/projects/{pid}/reviews/{vid}/withdraw` | Owner | 사유(`reason`), `expected_hash` | READY_FOR_REVIEW→WITHDRAWN, `review_events(kind=WITHDRAWN, owner_id)` insert, 해당 review challenge 폐기 (L194, L1239, L836) | 200 | `expected_hash` 불일치(HTTP 미정, L1134 `REVIEW_VERSION_CONFLICT` 예시, §6); 종결 버전 철회 거부(HTTP·코드 미정, §6) |
| GET | `/app/projects/{pid}/signoffs/{sid}` | Owner | — | 증빙 및 PDF status, 정정 기록 (L1240) | 200 | — |
| POST | `/app/projects/{pid}/signoffs/{sid}/notes` | Owner | 정정 사유(`reason`) | `signoff_notes` append (L311, L1241) | 201 | — |
| POST | `/app/projects/{pid}/signoffs/{sid}/pdf/retry` | Owner | — | FAILED: 같은 행·generation으로 재시도; READY 무결성 사고 대응만 새 generation; 동일 `template_version` (L1242, L1119) | 202 | 진행 중 artifact 존재 시 `uq_pdf_inflight` 위반(HTTP·코드 미정, §6) (L889) |
| GET | `/app/projects/{pid}/signoffs/{sid}/pdf` | Owner | — | READY artifact의 60초 signed GET URL 및 hash; 파일 해시 검증 실패 시 URL 미발급·운영자 조사 (L313, L1243) | 200 | 409 pending/failed(코드 미정, §6) (L1243) |
| GET | `/portal/{public_id}/reviews/{vid}` | Visitor | — | 공개 동결 checklist, 동의 전문, build_id, hash, masked email; APPROVED면 해당 버전 `signoff_id`만 제공(PDF·승인자 이름·이메일은 grant 전 미노출) (L1262, L1271) | 200 | — |
| POST | `/portal/{public_id}/reviews/{vid}/signature` | Visitor | multipart PNG(최대 1MiB) | review READY 확인, 현재 session을 uploader로 바인딩, SIGNATURE asset STAGED→READY·server digest (L309~L310, L1263) | 201 `{asset_id}` | 413 FILE_TOO_LARGE / 415 UNSUPPORTED_MEDIA (L1145) |
| POST | `/portal/{public_id}/reviews/{vid}/otp` | Visitor | `purpose`=APPROVE/DOWNLOAD | 대상 이메일은 서버가 선택(임의 주소 입력 없음), 한도 확인, 새 challenge 발급·이전 challenge 무효화, 메일 outbox; APPROVE는 ACTIVE만 (L194, L1264, L1271) | 202 `{challenge_id,expires_at}` | 409 STATE_CONFLICT(PAUSED 등에서 APPROVE) (L1247); 한도 초과 429(코드 미정, OI-028) (L194, L1336, L1338); 503(Redis 장애 fail-closed, 코드 미정, OI-033) (L1338) |
| POST | `/portal/{public_id}/reviews/{vid}/approve` | O | `version_hash`, `challenge_id`, `code`, `signer_name`, `title?`, `signature_method`, `signature_asset_id?`, `checked_item_ids[]`, `agreed_checks[]`, `typed_consent?` | TX10: 락·검증·OTP consume, `signoffs` insert, review APPROVED, `pdf_artifacts`(PENDING)·PDF job 동시 commit; ACTIVE만 (L310, L1117, L1265) | 201 `{signoff_id,pdf_status}` (`pdf_status`=PENDING) (L313, L1265) | 400 INVALID_OTP (L1139); 403 APPROVER_REQUIRED(적용 조건 §6) (L1141); 409 STATE_CONFLICT(PAUSED) (L1247); 409(다른 제출, 코드 미정, OI-027) (L310); hash 불일치(HTTP 미정, OI-025) |
| POST | `/portal/{public_id}/reviews/{vid}/reject` | O | `version_hash`, `challenge_id`, `code`, `reason`(최대 2,000자) | TX10: OTP 인증 후 CHANGES_REQUESTED, `review_events(kind=CHANGES_REQUESTED, challenge_id)`; ACTIVE만 (L309, L1117, L1266) | 200 `{status:CHANGES_REQUESTED}` | 400 INVALID_OTP; 409 STATE_CONFLICT(PAUSED) (L1247) |
| POST | `/portal/{public_id}/signoffs/{sid}/download-grant` | O(DOWNLOAD) | `challenge_id`, `code` | TX11: APPROVED 확인, 당시 이메일·DOWNLOAD purpose·session 바인딩 검증, 10분 grant 발급(기존 grant 원자적 교체) (L194, L1118, L1267, L1271) | 200 `{expires_at}` | 400 INVALID_OTP (L1139) |
| GET | `/portal/{public_id}/signoffs/{sid}` | D | — | 고객용 증빙 상태 및 정정 기록 (L1268) | 200 | grant 없음·만료(HTTP·코드 미정, §6) |
| GET | `/portal/{public_id}/signoffs/{sid}/pdf` | D | — | READY artifact short URL+hash (60초 signed URL) (L313, L1269) | 200 | pending/failed(HTTP·코드 미정, §6) |

### 3.2 DTO 필드

**검수 요청 입력** (`POST .../milestones/{mid}/reviews`, L307, L1236)
| 필드 | 규칙 | 근거 |
|---|---|---|
| `public_item_ids` | 공개 항목만; 포함 기능 ID·고객용 제목·완료 상태를 snapshot에 저장 | L307, L1116 |
| `checklist[]` | 1~30개 | L307 |
| `staging_url` | 허용된 HTTPS 링크만 표시, 서버가 fetch하지 않음 | L307 |
| `build_id` | Owner 입력 배포/빌드 식별값(예: CI build ID/배포 SHA), 자체 진술이며 독립 검증 아님을 표시 | L307 |
| `approver_email` | 지정 승인 이메일. 변경은 새 버전 | L307, L311 |
| `consent_version` | 코드 상수의 등록 버전 → 필수 동의 문구 2개 전문. 미등록 422 | L307, L1236 |

**snapshot 구성 요소** (L307~L308): 고객용 제목/설명(마일스톤 `client_title`·`client_description` 복사), 포함 기능 ID·고객용 제목·완료 상태, 체크리스트, 검수 URL, build_id, 동의 전문 2개, 지정 승인 이메일, 당시 baseline version. 정확한 JSON 스키마는 미정(§6).

**해시 정규화** (L308): RFC 8785 JCS 호환, UTF-8, 날짜 ISO 8601 UTC 고정(`Z`, L1129), 금액/부동소수 미사용, 배열 순서 명시(항목 `sort_index`+UUID), 해시 소문자 hex. DB JSONB에서 재정규화해 동일 hash 검사.

**공개 검수 DTO** (`GET /portal/.../reviews/{vid}`, L308, L1262, L1271): 공개 동결 checklist, 동의 전문, build_id, hash, 마스킹된 승인 이메일, 승인 대상 공개 항목만(내부 ID·계약 요약 제외). APPROVED 시 `signoff_id`만 추가. 스냅샷의 개인정보 원문은 권한 있는 양측만 접근한다 (L308).

**승인 입력** (`approve`, L309, L1265)
| 필드 | 규칙 | 근거 |
|---|---|---|
| `version_hash` | 현재 버전 hash와 일치 | L310, L1265 |
| `challenge_id`, `code` | APPROVE 목적 challenge; 트랜잭션 안에서 단일 사용 | L194 |
| `signer_name` | 1~100자 | L309, L844 |
| `title?` | 직급 선택(DB `signer_title` ≤100자) | L309, L846 |
| `signature_method` | `DRAWN` / `TYPED_CONSENT` | L847 |
| `signature_asset_id?` | DRAWN이면 필수, TYPED_CONSENT면 없음 | L860~L861 |
| `checked_item_ids[]` | 검수 체크리스트 전부 확인, 항목 ID 서버 검증 | L309 |
| `agreed_checks[]` | 필수 동의 2개 boolean 서버 검증 | L309 |
| `typed_consent?` | 접근성 대체 방식(이름 입력+명시적 전자적 동의) | L309 |

**동의 문구 예시** (PRD L309 원문 인용, 확정 문안 아님 — OI-016): '안내된 버전의 기능 동작을 확인했습니다.', '승인 이후 신규 변경은 별도 일정·비용 협의 대상임을 확인합니다.' 법적 권리 일괄 포기 아님 (L309).

**반려 입력** (`reject`, L1266): `version_hash`, `challenge_id`, `code`, `reason`(최대 2,000자, L309).

### 3.3 비즈니스 규칙

**검수 요청·동결 (TX09)**
1. Owner가 공개 마일스톤에서 검수 요청을 작성한다. 신규 검수는 ACTIVE 프로젝트에서만 가능 (L200, L307).
2. 같은 트랜잭션에서 project lock→milestone→review 순으로 잠그고 version 증가, 이전 READY 철회(`review_events.owner_id`=새 검수 요청 Owner, `reason`="새 검수 버전 요청으로 자동 철회"), OTP revoke, 공개 항목·현재 기준선·이메일 검증, 고객용 제목·설명 및 등록된 동의 버전 전문 동결, canonical hash 작성 (L1116).
3. 내용 변경은 기존 READY 버전 철회 후 새 버전 발행, 동일 row update 금지. 지정 이메일 변경도 새 버전. 승인 완료 후 기능 추가/수정은 신규 버전(과거 APPROVED 기록 유지) (L311).
4. 승인 전 Owner가 지정 이메일 권한을 계약상 확인한다. 이메일 인증은 사서함 소유 확인일 뿐 법적 대표권을 증명하지 않는다 (L51, L194, L307).

**OTP 흐름 (검수 전용)** — 공통 규칙(마스킹, 코드·HMAC·수명·시도 수, 재발송 간격·한도와 새 challenge 발급, project/session/review/목적/이메일 바인딩, APPROVE 단일 사용·DOWNLOAD 10분 grant, 회전/지정자 변경/검수 철회 시 폐기, 발송 작업 재시도와 사용자 재발송 구분)은 → `docs/10_auth_tenant.md` §3 R7 (PRD L194, L162).
5. `POST .../otp`의 대상 이메일은 해당 review의 지정 이메일을 서버가 선택하며 임의 주소 입력 기능 없음 (L1264, L1271).
6. APPROVE challenge는 TX10(승인·반려) 안에서 consume하고, DOWNLOAD challenge는 TX11에서 download grant 발급에 사용한다 (L1117~L1118).
7. Owner 철회(`withdraw`) 및 새 버전 요청에 따른 자동 철회 시 해당 review의 challenge를 revoke한다 (L1116, L1239).
8. 잘못된 OTP도 attempts 차감은 별도 commit한다. OTP가 틀리면 signoff 없음 (L1117).
9. PAUSED에서 승인·반려·APPROVE OTP 발급은 409 `STATE_CONFLICT` 및 안내 문구로 거부하고 READY 버전은 유지, RESUME 후 진행. COMPLETED/ARCHIVED는 기존 증빙 조회만(DOWNLOAD OTP 허용), PAUSED에서도 기존 증빙 다운로드 가능 (L200, L1247).

**승인 (TX10)**
10. signature asset은 STAGED→READY, server digest. 대체 동의는 파일 없음 (L310). signature asset의 project/session/review/kind/digest 일치 검증 (L1117).
11. 트랜잭션에서 project 및 review row lock, 활성 token/session/목적 OTP/시도수/만료/버전·hash/마일스톤/승인자/필수 체크 검증, OTP consume, 승인 시각 서버 UTC 1회 생성, 요청 IP(신뢰 프록시 체인만) 및 제한 길이 UA(≤512) 기록 (L310, L854, L1117).
12. `signoffs`에 승인 payload + SHA-256, review_hash, 서명 digest, challenge ID, 검수 항목/동의 전문, 확인된 이메일, 승인 방법 보존. 한 버전 승인 1건 UNIQUE. 승인·review 상태 전이·PDF outbox 동시 commit (L310).
13. 동일 멱등 키/이미 처리된 동일 승인은 기존 결과 반환, 다른 제출은 409. 파일 실패/DB 롤백 시 미참조 파일 정리(READY 서명은 `qb_retention` 전용). 승인 실패 시 다시 제출 가능 (L310).
14. 서명 방법과 동의 표현을 증빙에 명시 (L309).

**반려**
15. 반려는 동일 버전·OTP 인증 후 사유 입력(최대 2,000자), CHANGES_REQUESTED 기록. 승인자가 아니면 반려 사유를 제출할 수 없다 (L309).

**증빙 보호**
16. payload append-only, 앱 계정 UPDATE/DELETE 불가; review snapshot과 승인자 변경 불가; PDF artifact 별도 테이블. 제한된 보존 담당 DB role로만 기간 만료 삭제 가능 (L312) → 보존 정책 `docs/90_security_privacy_ops.md` §1.
17. 잘못된 승인 정정은 `signoff_notes`에 사유·작성자·시각 append-only. 원본 취소/법적 효력 단정 금지. PDF에도 원본과 별도 정정 기록 표시, 원본 PDF 변경 안 함 (L311).
18. '공식 인증/위변조 불가능' 표현 금지. PDF는 승인 기록의 사본이며 법적 대표권·실제 구현 시점·전자서명 효력을 보장하지 않는다. DB 최고 권한 공격 시 hash와 원본 동시 변경 가능함을 한계로 명시 (L312).

**PDF (TX12)**
19. 승인 API는 즉시 201 `signoff_id`, `pdf_status=PENDING` (L313).
20. 고정 WeasyPrint 템플릿, 한글 폰트, escape, 네트워크/파일 접근 차단 custom fetcher(승인된 로컬 폰트·검증된 서명 바이트만), CPU/메모리/시간 제한 (L313).
21. 출력: UTC/KST·검수 버전·양측 공개 내용·동의·서명·hash·한계 설명. IP/UA는 PDF에 노출하지 않음. artifact digest 및 `template_version` 저장 (L313).
22. 실패해도 승인 유지, FAILED 표시 및 Owner 재시도(같은 행, generation 불변). READY 이후 무결성 사고 재생성은 새 generation 행, `uq_pdf_inflight`로 동시 1건 제한. 재시도는 같은 template version (L313, L1119).
23. job lock+lease_token, domain version 검사, PDF READY asset 생성 후 signoff와 동일 scope 검증 (L1119).

**다운로드**
24. 승인자 다운로드는 당시 이메일 재인증 grant, Owner는 app 인증 (L313).
25. 60초 signed GET URL(파일명 안전·no-store, 유출 시 TTL 동안 접근 가능); 회전·철회 시 새 URL 발급 차단; 파일 해시 검증 실패 시 URL 미발급, 운영자 조사 (L313).
26. TX11: project lock→review→challenge; APPROVED 확인, 당시 이메일과 DOWNLOAD purpose, session 바인딩; signoff→review와 challenge→review 일치 검증. 서명 asset은 uploader·review·kind 일치 (L1118).
27. 승인 직후 예외: 최초 승인 응답 직후 APPROVE challenge 성공을 기반으로 동일 세션에 10분 DOWNLOAD grant를 원자적 생성할 수 있다(같은 challenge 재소비 없음, 만료 후 DOWNLOAD OTP). `download_grants.challenge_id`는 승인 challenge 또는 DOWNLOAD challenge 가능. 새 DOWNLOAD grant 발급 시 기존 grant를 원자적으로 교체 (L1271).

## §4 화면

공통 UI·디자인 토큰·접근성·카톡 인앱 → `docs/80_ui_common.md` §2, 고객 문구 원칙 → `docs/80_ui_common.md` §3.

| 화면 / 경로 | 대상 | API 매핑 | 필수 UX 상태 | 근거 |
|---|---|---|---|---|
| `/app/projects/{pid}/milestones` | Owner | milestones, reviews, signoffs, pdf/retry | 버전 동결, 반려/철회/승인 이력, PDF 실패 및 재시도 | L1370 |
| `/p/{public_id}/reviews/{vid}` | Approver | review, otp, signature, approve/reject | 버전·배포 ID·동의, OTP 만료/오류, PAUSED 승인·반려 및 APPROVE OTP 불가 안내, 서명 또는 대체 동의, 재검수 안내 | L1375 |
| `/p/{public_id}/signoffs/{sid}` | Approver | download-grant, signoff, pdf | 승인 완료와 PDF 준비 분리, 만료 시 재인증, 파일 오류 안내 | L1376 |

화면 규칙:
- 승인 완료 직후 '승인 기록 완료 / PDF 발급 준비 중'을 즉시 표시 (L313).
- 검수 화면에 배포 ID는 자체 진술이며 코드/배포 실체에 대한 독립 검증이 아님을 표시. URL은 허용된 HTTPS 링크만 표시 (L307).
- 고객은 버전 ID 및 hash를 확인할 수 있어야 한다 (L309). 정확한 체크리스트/문구는 검수 버전에서 읽는다 (L309).
- 캔버스 서명 불가 시 동일 동의의 키보드 대체 방식 제공 (L1390 → 80 §2 소유, 참조).
- 승인 전 화면에서 PDF·승인자 이름·이메일 미노출, 이메일은 마스킹 (L1271).
- 공개 APPROVED 상태에서 PDF가 필요하면 해당 버전의 signoff_id만으로 `/p/{public_id}/signoffs/{sid}`로 이동 (L1271).

## §5 검증 기대값

### T13 (PRD L1473)
| # | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| 13-1 | 승인자가 버전 v1 화면을 연 뒤 Owner가 같은 마일스톤에 새 검수 요청(v2) | v1은 WITHDRAWN(`review_events.kind=WITHDRAWN`, `reason`="새 검수 버전 요청으로 자동 철회"), v1 challenge revoke, v2 READY_FOR_REVIEW, 마일스톤당 READY 1건 | L1116, L804 |
| 13-2 | v1 hash로 approve/reject 제출 | 거부, signoff·review_events 미생성 | L310, L1473 |
| 13-3 | 승인 후 검수 URL 내용이 바뀜 | 서버는 URL을 fetch하지 않으며 snapshot·hash·build_id 기록은 변하지 않음 | L307, L1473 |
| 13-4 | 다른 이메일 대상 challenge / 만료된 challenge / attempts 5회 소진 / 이미 consume된 challenge / 다른 portal session / 다른 review 버전의 challenge로 approve | 각각 거부, signoff 없음. 잘못된 OTP는 attempts가 별도 commit으로 증가 | L194, L814, L1117 |
| 13-5 | 메일 발송 job 재시도 vs 사용자 재발송 | job 재시도는 같은 challenge(암호문 삭제 전까지만, 만료/사용/철회 challenge 미발송); 사용자 재발송은 새 challenge·이전 무효화, 60초·시간당 3회 한도 공유 | L162, L194 |
| 13-6 | PAUSED 프로젝트에서 approve / reject / `otp` purpose=APPROVE | 409 `STATE_CONFLICT`, READY 버전 유지 | L1247 |
| 13-7 | 13-6 이후 RESUME | 같은 READY 버전으로 OTP·승인 정상 진행 | L200, L1247 |
| 13-8 | 미등록 `consent_version`으로 검수 요청 | 422, review 미생성 | L307, L1236 |
| 13-9 | 등록 버전으로 요청 후 코드 상수 문구 변경 | 기존 버전 snapshot의 동의 전문 불변, hash 재계산 결과 동일 | L308, L1116 |

### T14 (PRD L1474)
| # | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| 14-1 | 같은 READY 버전에 동시 approve 2건 / approve·reject 동시 | 한 전이만 성공, `signoffs.review_id` UNIQUE, 나머지는 거부(응답 코드 미정, OI-027) | L208, L310, L842 |
| 14-2 | 같은 Idempotency-Key·같은 payload 재제출 / 다른 payload | 기존 결과 반환 / 409 | L310 |
| 14-3 | 서명 저장(S3) 실패 또는 DB rollback | signoff 없음, 미참조 STAGED/READY 파일 정리(READY 서명은 `qb_retention`), 재제출 가능 | L310 |
| 14-4 | 승인 후 snapshot JSONB 재정규화 | `snapshot_hash`와 일치; `payload_hash`, `signature_digest`도 원본 재계산과 일치 | L308, L310 |
| 14-5 | 일반 앱 role로 `signoffs`·`signoff_notes`·`review_events` UPDATE/DELETE | 예외 `immutable evidence` (ERRCODE 23514) | L1002~L1011 |
| 14-6 | 일반 앱 role로 종결 `review_versions` UPDATE 또는 DELETE, READY 상태에서 snapshot 변경 | 예외 `review snapshot is frozen` / `review version cannot be deleted` | L1013~L1025 |
| 14-7 | READY `pdf_artifacts` UPDATE/DELETE (일반 role) | 예외 `frozen record` | L1026~L1042 |
| 14-8 | `signature_method=TYPED_CONSENT`, 파일 없음 | 승인 성공, `signature_asset_id`·`signature_digest` NULL, 증빙에 방법 명시 | L309, L861 |
| 14-9 | 다른 session/review 바인딩 signature asset으로 approve | 거부 | L1117 |

### T15 (PRD L1475)
| # | 입력 | 기대 결과 | 근거 |
|---|---|---|---|
| 15-1 | 렌더 오류 | artifact FAILED, signoff·review APPROVED 유지 | L313 |
| 15-2 | FAILED에서 `pdf/retry` | 같은 행·같은 generation이 PENDING으로 재진행, 동일 template_version | L209, L1242 |
| 15-3 | 렌더 중 worker kill / 같은 PDF job 중복 실행 | lease 만료 후 재처리, `uq_pdf_inflight`·lease_token으로 결과 1회 반영, READY artifact 1건 | L889, L1119 |
| 15-4 | READY 이후 무결성 사고 재생성 | 새 generation 행 생성, 기존 READY 행 불변, 동일 snapshot·template_version | L209, L313 |
| 15-5 | 긴 한글·여러 페이지·서명 포함 | 정상 렌더, UTC/KST·버전·동의·서명·hash·한계 설명 포함, IP/UA 미포함 | L313 |
| 15-6 | 템플릿 입력에 `file://`, 내부 IP, 외부 URL | fetch 차단, 승인된 로컬 폰트·검증된 서명 바이트만 로드 | L313, L1475 |
| 15-7 | Owner `GET .../signoffs/{sid}/pdf` PENDING/FAILED | 409 | L1243 |
| 15-8 | 승인자 grant 만료 후 PDF 요청 | 거부, DOWNLOAD OTP로 재인증 필요 | L313, L1271 |

## §6 미결·PRD 불명확

1. **PRD L805 vs 계약 §2**: `ALTER TABLE assets ADD CONSTRAINT fk_asset_review ... REFERENCES review_versions` — 대상 테이블은 `assets`(60 소유)지만 `review_versions`(50) 생성 직후에 위치. 이 문서는 60 소유로 보고 참조만 했다. head_agent 확인 필요. (OI-046)
2. **PRD L307·L1236**: 미등록 `consent_version` 422의 오류 코드 미정(PRD 근거 없음). `VALIDATION_ERROR`(L1146)인지 별도 코드인지 결정 필요. `consent_version`별 문구 2개의 확정 목록도 PRD에 예시만 있음(L309 "동의 문구 예"). (OI-016, OI-001)
3. **PRD L1134**: `REVIEW_VERSION_CONFLICT`는 오류 JSON 예시에만 등장하며 HTTP 상태·적용 조건(hash/expected_hash 불일치) 미정. (OI-025)
4. **PRD L1141**: `APPROVER_REQUIRED`(403)의 적용 조건 미정(PRD 근거 없음). (OI-035)
5. **PRD L1243**: Owner PDF 조회 pending/failed 409의 오류 코드 미정. 포털 `GET /portal/.../signoffs/{sid}/pdf`의 pending/failed·grant 만료 응답(HTTP·코드)도 미정. (OI-027)
6. **PRD L1242·L889**: 진행 중 artifact가 있을 때 retry 요청의 응답 미정. (OI-027)
7. **PRD L200 vs L1236, L208**: 신규 검수 요청은 ACTIVE만 가능하나 비ACTIVE 요청 시 HTTP·코드 미정. 종결 버전에 대한 철회·승인·반려 및 동시 승인 경합 패자의 응답 코드도 미정(L208 "한 전이만 성공"만 명시). (OI-027)
8. **PRD L307~L308**: snapshot JSON 스키마(필드명), `sort_index`의 출처(체크리스트/항목에 sort_index 컬럼 없음) 미정. JCS 구현 라이브러리·test vector는 PoC에서 선정(L1609). (OI-095)
9. **PRD L309**: "직급 선택"의 선택지 목록 미정. API 필드명 `title?`(L1265)과 DB `signer_title`(L846) 명칭 차이. (OI-096, OI-082)
10. **PRD L313 vs L1243·L1269**: 무결성 사고로 READY generation이 여러 개일 때 반환할 artifact(최신 generation 여부) 미정. (OI-097)
11. **PRD L1271**: 승인 직후 10분 DOWNLOAD grant는 "생성할 수 있다"로 선택 사항. 구현 여부 결정 필요. (OI-006)
12. **PRD L929 vs L369**: `otp_mail_secrets.challenge_id`는 단일 컬럼 FK(`REFERENCES otp_challenges(id)`)로 복합 FK 원칙(`(project_id,id)`)의 예외. 의도 확인 필요. (OI-042)
13. **PRD L890~L900**: `download_grants`의 challenge FK는 `(project_id,challenge_id)`만 참조하여 challenge→review→signoff 일치는 DDL로 강제되지 않음. TX11 서비스 검증(L1118)에 의존. (OI-098)
14. **PRD L313**: "엄격한 즉시 회수 요구 시 인증 proxy streaming으로 전환" — MVP 적용 여부 미정. (OI-099)
15. **PRD L309 vs §8.3 L1335**: 서명 PNG 최대 1MiB(L309)와 첨부 5MiB(L1335)는 별도 한도이며, 서명 픽셀·재인코딩 등 상세 검증 규칙은 60/00 §7 소유 — 서명 PNG에 동일 적용되는지 명시 없음. (OI-031)
16. **D06 반영 확인**: "요청 시 검수 버전 동결(L308), 지정 이메일 인증(L194), 승인 증빙 불변(L312, L1002~L1025), PDF 비동기(L313)" 모두 본문 반영 확인. §13 SIGN-01~08, AUTH-03 반영 위치(§4.2, §4.3, §5.4, §6.2~3, §7.5~6)도 본문과 일치.
