# QuietBridge 공통 규약

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §0(L9~L28), §2.2(L66~L77), §3.3(L158~L164), §4.3 총칙부(L212), §6.2 `idempotency_records`(L952~L964), §6.3 멱등 보존(L1123), §7.1(L1127~L1148), §8.3 수치 한도(L1326~L1338), 본문 전체의 오류 코드·HTTP 오류 언급  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md` · 미결 통합(`OI-nnn`): `docs/99_open_issues.md`

---

## §1 문서 규칙 MUST/SHOULD/LATER, 개정 결정 D01~D10 요약

### 1.1 요구 수준 표기
| 표기 | 의미 | 근거 |
|---|---|---|
| MUST(필수) | MVP 출시 게이트에 포함 | (PRD §0 L13) |
| SHOULD(권장) | 구현 방안을 제시하되 필수 조건을 약화하지 않는 대안 가능 | (PRD §0 L13) |
| LATER(후속) | MVP 코드·UI·API·DB에 선구현하지 않는다 | (PRD §0 L13) |

### 1.2 문서 운영 규칙
- 갱신본은 `PRD_REVIEW_V2.md` C절 권장안 및 B절 구현메모를 반영한 것이며 원본 PRD는 보존한다. 확정 결정은 `work/DECISIONS.md`, 정정 계약은 `docs/`(00_common → DB → API → 화면)에 기록하며 이후 `docs/` 계약을 우선한다 (PRD §0 L11).
- §2 제품 범위, §4 권한·상태 전이, §6 DB, §7 API는 함께 변경한다 (PRD §0 L14).
- API 권한은 서버에서 강제하며 화면 숨김을 접근 통제 수단으로 사용하지 않는다 (PRD §0 L14).
- DDL에 표현할 수 없는 도메인 제약은 §6.3 트랜잭션 명세가 필수다 (PRD §0 L14) → `docs/02_db_core.md` §6.
- 사용자 확정 사항: Toss 결제는 v2, 모든 후순위 항목은 v3, MVP 엄격 제한 (PRD §0 L15).
- 숫자·기간·정책은 검수 권고를 구체화하기 위해 채택한 **초기 설계값**이며 PoC/계약/파일럿으로 조정 가능하다. 보안·격리·증빙 규칙을 낮추는 변경은 재검수한다 (PRD §0 L15). 초기 정책값 변경 시 관련 PRD·DDL·API·테스트를 동시에 개정한다 (PRD §14.2 L1618).

### 1.3 개정 결정 D01~D10
| ID | 개정 결정 | PRD 적용 위치 | 근거 |
|---|---|---|---|
| D01 | 공용 열람 링크, 무로그인 접수, 요청별 비밀 조회권, 지정 승인 이메일 OTP | §4, §5.3~5.4, §7 | (PRD §0 L19) |
| D02 | GitHub.com, 프로젝트당 저장소 1개, Issues/Milestones 중심, PR 보조 | §5.1 | (PRD §0 L20) |
| D03 | 링크 검증은 해시, 원문 재복사용 별도 KMS 암호문, 즉시 회전/세션 폐기 | §4.2 | (PRD §0 L21) |
| D04 | 확정 계약 기준선 버전, 항목별 최종 판정, 수정 사용 원장 | §5.1, §5.3 | (PRD §0 L22) |
| D05 | 공개된 최초 계약 이슈 기반 완료율; 미산정·오래된 동기화 표시 | §5.2 | (PRD §0 L23) |
| D06 | 요청 시 검수 버전 동결, 지정 이메일 인증, 승인 증빙 불변, PDF 비동기 | §5.4 | (PRD §0 L24) |
| D07 | 텍스트 전용 AI, 공급자 승인 게이트, 한도·fallback·사람 검토 | §8 | (PRD §0 L25) |
| D08 | MVP 무료 베타만; 모든 Toss/구독 과금은 v2 게이트 | §2, §12 | (PRD §0 L26) |
| D09 | 프로젝트 단위 집중 모드, 응답 슬롯·미확인 인박스, 이메일/푸시 Digest 없음 | §5.2 | (PRD §0 L27) |
| D10 | 단일 소유자·활성 프로젝트 1개, 핵심 4루프, 6주 목표(보장 아님) | §2, §11 | (PRD §0 L28) |

본문 반영 여부 확인 결과는 §9.1에 둔다.

---

## §2 제품 제약·언어·시간대

| 항목 | MVP 정책 | 근거 |
|---|---|---|
| 사용 대상 | 초대/승인된 파일럿 개발자(`beta_allowlist`); 사용자당 워크스페이스 1개, 1인 운영 모델(Owner 1명) | (PRD §2.2 L70) |
| 프로젝트 | 워크스페이스당 ACTIVE+PAUSED 합계 최대 1개. 종료된 프로젝트는 보존기간 동안 읽기 전용. 폐기된 DRAFT(DISCARDED)는 읽기 불가·목록 제외. 새 활성 프로젝트 생성은 이전 프로젝트 종료/보관 후 가능 | (PRD §2.2 L71) |
| GitHub | GitHub.com만; 활성 프로젝트당 단일 repository, 프로젝트 간 동일 repo 중복 활성 연결 금지. 수동 진척 전용 프로젝트 미지원. GitHub 권한/연결 불가 시 안내 및 기존 정보 읽기 | (PRD §2.2 L72) |
| AI | 서버 한도 내에서만 동작, 승인된 공급자 1개 어댑터 우선. 이미지 내용 AI 분석 없음, 모델 자동 전환 없음 | (PRD §2.2 L73) |
| 알림 | 개발자 인앱 미확인 수, 고객에게는 카톡 수동 공유. 이메일은 승인 OTP 등 보안·서비스 필수 메일만. 자동 카톡/푸시/브리핑 메일 없음 | (PRD §2.2 L74) |
| 검수 | 버전당 승인자 1명, 지정 이메일 확인, 서명 또는 접근성 대체 동의, 추가 변경은 신규 검수 버전으로 | (PRD §2.2 L75) |
| 비용 | 무료 베타, 카드 정보/빌링키/유료 구독/결제 UI/결제 웹훅 없음. 사용량 제한은 과금과 무관한 운영 안전장치 | (PRD §2.2 L76) |
| 언어/시간 | 한국어, Asia/Seoul 응답 슬롯 및 일정, DB `timestamptz`(UTC 표준), API 출력 ISO 8601 `+09:00` 및 외부 시간 표시 KST; API 입력은 오프셋 필수 | (PRD §2.2 L77) |

- 시간 입출력의 API 상세 규약은 §5.2에 둔다 (PRD §7.1 L1129).
- 프로젝트 상태 전이 상세 → `docs/20_github_project_baseline.md` §2. 활성 1개 제약 DDL(`uq_workspace_active_project`, `uq_repo_active_project`) → `docs/20_github_project_baseline.md` §2.
- `beta_allowlist` 등록은 내부 CLI로만 한다 (PRD §7.7 L1281) → `docs/60_files_jobs_webhook.md` §3.

---

## §3 지속성·외부 작업 공통 규약 (총칙)

jobs/inbox/outbox/lease/DLQ/파일 STAGED→READY의 상세 규칙·DDL은 → `docs/60_files_jobs_webhook.md` §2·§3. 이 절은 모든 도메인이 따르는 총칙만 둔다.

1. **DB가 진실의 원천**: DB가 업무 상태 및 작업 원장의 진실의 원천이다. Redis는 유실될 수 있는 실행 가속 계층이며 로그인·포털 세션 권한은 DB에서 최종 확인한다 (PRD §3.1 L126).
2. **commit 후 응답**: 트랜잭션에서 도메인 변경과 outbox를 함께 commit하고, API는 commit 후 성공 응답한다 (PRD §3.3 L160).
3. **웹훅 durable ACK**: 서명 검증·허용 필드 추출·inbox insert와 처리 job을 함께 commit한 뒤 200 ACK. 중복 delivery ID는 같은 결과로 ACK. 원문 body는 서명 검증 메모리에서만 사용하고 로그/DB 저장 금지 (PRD §3.3 L160) → 상세 `docs/60_files_jobs_webhook.md`.
4. **작업 claim·lease**: 작업은 DB에서 claim하고 lease로 보호하며, Redis 큐 유실 시 DB 기준으로 복구한다 (PRD §3.3 L161) → `docs/60_files_jobs_webhook.md` §3.3.
5. **한 번만 적용**: 내부 결과는 작업별 dedupe key와 조건부 전이로 한 번만 적용한다. 외부 API는 exactly-once 보장으로 표현하지 않는다 (PRD §3.3 L162). 결과 불명 Issue 생성은 `UNKNOWN` 후 원격 대사/수동 확인 전 자동 재호출 금지 (PRD §3.3 L162) → `docs/40_request_scope.md`. OTP 메일 재시도와 사용자 재발송 구분 (PRD §3.3 L162) → `docs/50_review_signoff.md`.
6. **재시도·DLQ**: 외부 일시 장애는 제한된 재시도, 영구 거부는 즉시 실패 처리하고 실패 작업은 운영자가 동일 작업 키로 재처리한다 (PRD §3.3 L163) → `docs/60_files_jobs_webhook.md` §3.3.
7. **작업 보존**: 처리 중·실패 작업과 수신함은 해결 전 자동 삭제하지 않는다 (PRD §3.3 L163) → `docs/60_files_jobs_webhook.md` §3.3, 보존표 `docs/90_security_privacy_ops.md`.
8. **파일 총칙**: DB STAGED 레코드 먼저 생성 → 크기/형식 검증 후 저장 → DB READY 반영. 실패·중단 파일 24h 내 정리. 도메인은 READY asset만 참조. 객체 키는 UUID 기반 비밀 아닌 값, 버킷 공개 ACL 차단. 승인 증빙 파일은 별도 보존 (PRD §3.3 L164) → 상세 `docs/60_files_jobs_webhook.md`.
9. **수평 확장**: DB 락·고유 키·lease 사용, 메모리 전용 락 금지 (PRD §3.1 L126).

---

## §4 상태 전이 총칙·멱등·expected_version/row_version

### 4.1 총칙
- `updated_at`은 DB trigger(가변 테이블) 또는 명시적 트랜잭션 값으로 갱신한다; 불변 이벤트는 `created_at`/`signed_at`만 둔다 (PRD §4.3 L212). trigger 함수·적용 테이블 → `docs/02_db_core.md` §4.
- 모든 변경에 idempotency key 및 필요한 `expected_version` 또는 If-Match를 사용한다 (PRD §4.3 L212).
- 사용자 변경은 도메인 상태/권한 확인 후 commit한다 (PRD §4.3 L212).
- 동시 수정은 409 후 최신 데이터 재조회 (PRD §4.3 L212). PATCH는 부분 변경이며 `expected_version` 및 경쟁 충돌을 검증한다 (PRD §7.1 L1129).
- `row_version`이 있는 엔티티는 milestones 포함 갱신 시 +1 (PRD §6.3 L1123). 애플리케이션의 row_version 증가는 별도 강제한다 (PRD §6.2 L988).

### 4.2 멱등 규칙
- 동일 key + 동일 요청 hash는 동일 결과, 다른 payload는 409 (PRD §4.3 L212) → 오류 코드 `IDEMPOTENCY_CONFLICT` (PRD §7.1 L1143).
- 비밀/OTP 포함 요청의 hash는 서버 비밀키 HMAC-SHA256으로 계산하며 평문·단순 OTP hash를 저장하지 않는다 (PRD §4.3 L212; DDL 주석 L956).
- mutating 요청에는 `Idempotency-Key`(UUID) 헤더 (PRD §7.1 L1129).
- 고객 제출·접수·OTP 발급 등 멱등 결과에 비밀 반환이 필요하면 암호화된 단기 결과를 보관하거나, 최초 응답 유실 시 기존 session grant로 receipt 재발급(이전 receipt 폐기)한다 (PRD §6.3 L1123).
- 멱등 레코드 보존 24h; 승인 및 Issue operation의 도메인 고유 제약은 영구(보존 기간 내) (PRD §6.3 L1123; §10.2 L1428).
- `result_ref`에는 비밀 원문을 저장하지 않는다; 재응답이 필요한 발급 비밀은 `result_secret_ciphertext`에 단기 envelope로 둔다 (PRD §6.2 L957~L958).

### 4.3 `idempotency_records` DDL (PRD §6.2 L952~L964 원문)
```sql
CREATE TABLE idempotency_records (
  scope_key text NOT NULL, -- app user/project 또는 portal session/project 등 서버 구성
  operation text NOT NULL,
  idem_key text NOT NULL,
  request_hash sha256_hex NOT NULL, -- 민감 요청은 서버 키 HMAC-SHA256
  result_ref jsonb NOT NULL, -- 비밀 원문 저장 금지
  result_secret_ciphertext bytea, -- 재응답이 필요한 발급 비밀의 단기 envelope
  kms_key_version text,
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  PRIMARY KEY(scope_key,operation,idem_key),
  CHECK((result_secret_ciphertext IS NULL)=(kms_key_version IS NULL))
);
```
- `sha256_hex` DOMAIN 정의 → `docs/02_db_core.md` §3.
- PRD DDL에 이 테이블 전용 INDEX/TRIGGER/ALTER/COMMENT는 없다 (PRD §6.2 L371~L1100 확인).

### 4.4 엔터티별 상태 전이 소유 문서 색인 (PRD §4.3 L198~L210)
| 엔터티 | 근거 | 소유 문서 |
|---|---|---|
| Project | (PRD §4.3 L200) | → `docs/20_github_project_baseline.md` §2 |
| GitHub connection | (PRD §4.3 L201) | → `docs/20_github_project_baseline.md` §2 |
| Baseline | (PRD §4.3 L202) | → `docs/20_github_project_baseline.md` §2 |
| Focus | (PRD §4.3 L203) | → `docs/30_focus_briefing.md` §2 |
| Briefing | (PRD §4.3 L204) | → `docs/30_focus_briefing.md` §2 |
| Request(parent) | (PRD §4.3 L205) | → `docs/40_request_scope.md` §2 |
| Request item | (PRD §4.3 L206) | → `docs/40_request_scope.md` §2 |
| Issue operation | (PRD §4.3 L207) | → `docs/40_request_scope.md` §2 |
| Review version | (PRD §4.3 L208) | → `docs/50_review_signoff.md` §2 |
| PDF artifact | (PRD §4.3 L209) | → `docs/50_review_signoff.md` §2 |
| Job | (PRD §4.3 L210) | → `docs/60_files_jobs_webhook.md` §2 |

---

## §5 API 공통 규약

### 5.1 기본
- Base `/api/v1`. JSON UTF-8, ID는 UUID (PRD §7.1 L1129).
- enum은 §4.3/§6과 동일 (PRD §7.1 L1129).
- 요청/응답 DTO는 ORM 직접 직렬화 금지 (PRD §7.1 L1129).
- 반환 ID는 내부 식별자이며 권한 토큰이 아니다 (PRD §7.1 L1129).
- SPA는 API와 동일 origin으로 배포. HTTPS/HSTS, CORS 기본 불허, CSRF 검증 적용 (PRD §3.1 L126).

### 5.2 시간
- 날짜/시각 출력은 RFC3339 ISO 8601 `+09:00` (PRD §7.1 L1129).
- 입력은 오프셋 필수(없으면 422, 임의 보정 금지), 다른 오프셋은 같은 시각으로 해석 (PRD §7.1 L1129).
- DB `timestamptz`, 검수 스냅샷 JCS 및 PDF UTC 표기는 `Z` 유지 (PRD §7.1 L1129).

### 5.3 검증
- Pydantic v2 `extra='forbid'`, 문자열 길이/배열 수·URL scheme 검증 (PRD §7.1 L1129).
- 모든 FK 경로·작성자·asset kind·JSON schema는 Pydantic과 service에서 검증; 일반 앱 role은 임의 project_id를 바인딩할 수 없도록 인증 컨텍스트에서 scope를 생성 (PRD §6.3 L1123).
- 모든 URL ID는 인증 주체의 workspace/project 하위에서 조회한다. 다른 테넌트 또는 다른 프로젝트 객체는 404, 유효 주체의 금지 행위는 403 (PRD §4.1 L182).

### 5.4 Idempotency-Key
- mutating 요청에는 `Idempotency-Key`(UUID) (PRD §7.1 L1129). 의미·저장은 §4.2·§4.3.

### 5.5 CSRF·Origin
- 인증 쿠키 기반 변경은 `X-CSRF-Token` 및 Origin 검사; OAuth callback/웹훅은 각 인증 방식 (PRD §7.1 L1129).
- 신규 portal session exchange는 아직 CSRF 토큰이 없으므로 same-origin Origin 확인 및 JSON Content-Type을 강제한다. 신규 session 성립 후 CSRF를 반환하며 이후 mutation에 필수 적용 (PRD §7.1 L1129).
- 세션·쿠키 수명 및 CSRF 토큰 바인딩 상세 → `docs/10_auth_tenant.md` (PRD §4.2 L186, L192).

### 5.6 캐시 금지
- 인증 응답·포털 응답·signed URL은 `no-store` (PRD §7.1 L1129). 포털 추가 헤더(`Referrer-Policy`, `X-Robots-Tag`) → `docs/10_auth_tenant.md` (PRD §4.2 L192).

### 5.7 페이지네이션
- list는 기본 20 / 최대 100, `(created_at,id)` 또는 명시된 정렬 기준의 opaque cursor; cursor scope에 서명 (PRD §7.1 L1129).

### 5.8 PATCH
- 부분 변경, `expected_version` 및 경쟁 충돌 검증 (PRD §7.1 L1129). 충돌 시 409 (§4.1).

### 5.9 비동기 202
- 비동기 작업은 202 + `job_id` 또는 도메인 상태 조회 URL 반환 (PRD §7.1 L1129). 작업 상태 조회 API → `docs/60_files_jobs_webhook.md` §3.
- PDF 생성은 승인 성공과 독립(승인 응답 201) (PRD §7.1 L1129) → `docs/50_review_signoff.md`.

### 5.10 웹훅 200
- webhook은 200 ACK (PRD §7.1 L1129). 상세 → `docs/60_files_jobs_webhook.md` §3.

---

## §6 오류 표준·공통 오류 코드 카탈로그

### 6.1 오류 응답 형식
메시지는 한국어, 세부 내부 예외 미노출 (PRD §7.1 L1131).
```json
{"error":{"code":"REVIEW_VERSION_CONFLICT","message":"검수 대상이 변경되었습니다. 다시 확인해 주세요.","request_id":"trace-id","retryable":false}}
```
(PRD §7.1 L1134)

| 필드 | 의미 | 근거 |
|---|---|---|
| `error.code` | 오류 코드(아래 카탈로그) | (PRD §7.1 L1134) |
| `error.message` | 한국어 메시지 | (PRD §7.1 L1131, L1134) |
| `error.request_id` | 추적 ID | (PRD §7.1 L1134) |
| `error.retryable` | 재시도 가능 여부 | (PRD §7.1 L1134) |

### 6.2 HTTP별 규약 (PRD §7.1 표)
| HTTP | 코드 예시 | 규약 | 근거 |
|---|---|---|---|
| 400 | INVALID_INPUT / INVALID_OTP | 구체적 필드 오류, 비밀 값 반사 금지 | (PRD §7.1 L1139) |
| 401 | SESSION_REQUIRED / SESSION_EXPIRED | 개발자 로그인 또는 포털 링크 재진입 | (PRD §7.1 L1140) |
| 403 | FORBIDDEN / CSRF_INVALID / APPROVER_REQUIRED | 행위 권한 없음 | (PRD §7.1 L1141) |
| 404 | NOT_FOUND | 존재 여부·다른 테넌트 구분 금지 | (PRD §7.1 L1142) |
| 409 | VERSION_CONFLICT / STATE_CONFLICT / LIMIT_ACTIVE_PROJECT / IDEMPOTENCY_CONFLICT / ISSUE_UNKNOWN | 새로고침·조치 필요 | (PRD §7.1 L1143) |
| 410 | LINK_EXPIRED / INTAKE_EXPIRED | 유효한 권한에서 만료 확인 시; 익명 비밀 불일치는 동일 일반 오류 | (PRD §7.1 L1144) |
| 413/415 | FILE_TOO_LARGE / UNSUPPORTED_MEDIA | 업로드 제한 | (PRD §7.1 L1145) |
| 422 | VALIDATION_ERROR | Pydantic 필드 오류(입력 비밀 제거) | (PRD §7.1 L1146) |
| 429 | RATE_LIMITED / AI_BUDGET_EXCEEDED | Retry-After, 수동 접수·회신 fallback | (PRD §7.1 L1147) |
| 503 | PROVIDER_UNAVAILABLE | 수동 경로·재시도 안내 | (PRD §7.1 L1148) |

### 6.3 오류 코드 카탈로그 (PRD 전체에서 등장한 코드)
| 코드 | HTTP | 의미(PRD 문언 기준) | 출처 |
|---|---|---|---|
| INVALID_INPUT | 400 | 구체적 필드 오류, 비밀 값 반사 금지 | L1139 |
| INVALID_OTP | 400 | OTP 오류(비밀 값 반사 금지) | L1139 |
| SESSION_REQUIRED | 401 | 개발자 로그인 또는 포털 링크 재진입 필요 | L1140 |
| SESSION_EXPIRED | 401 | 세션 만료; 개발자 로그인 또는 포털 링크 재진입 | L1140 |
| FORBIDDEN | 403 | 행위 권한 없음(유효 주체의 금지 행위) | L1141, L182 |
| CSRF_INVALID | 403 | CSRF 검증 실패 | L1141 |
| APPROVER_REQUIRED | 403 | 지정 승인자 권한 필요 | L1141 |
| NOT_FOUND | 404 | 존재 여부·다른 테넌트 구분 금지(다른 테넌트/프로젝트 객체 포함) | L1142, L182 |
| VERSION_CONFLICT | 409 | 버전 충돌; 새로고침 필요 | L1143, L212 |
| STATE_CONFLICT | 409 | 상태 충돌. PAUSED 프로젝트에서 승인·반려·APPROVE OTP 발급 거부에 사용 | L1143, L1247 |
| LIMIT_ACTIVE_PROJECT | 409 | 활성 프로젝트 한도 초과 | L1143 |
| IDEMPOTENCY_CONFLICT | 409 | 동일 Idempotency-Key에 다른 payload | L1143, L212 |
| ISSUE_UNKNOWN | 409 | Issue 생성 결과 불명(UNKNOWN) 상태로 조치 필요 | L1143 |
| REVIEW_VERSION_CONFLICT | (미표기) | "검수 대상이 변경되었습니다. 다시 확인해 주세요." 오류 형식 예시에만 등장 | L1134 |
| LINK_EXPIRED | 410 | 유효한 권한에서 링크 만료 확인 시 | L1144 |
| INTAKE_EXPIRED | 410 | 유효한 권한에서 접수 만료 확인 시 | L1144 |
| FILE_TOO_LARGE | 413 | 업로드 크기 제한 초과 | L1145 |
| UNSUPPORTED_MEDIA | 415 | 허용되지 않는 형식 | L1145 |
| VALIDATION_ERROR | 422 | Pydantic 필드 오류(입력 비밀 제거) | L1146 |
| RATE_LIMITED | 429 | 속도 제한 초과, Retry-After | L1147, L1338 |
| AI_BUDGET_EXCEEDED | 429 | AI 예산 초과, 수동 접수·회신 fallback | L1147 |
| PROVIDER_UNAVAILABLE | 503 | 외부 공급자 장애; 수동 경로·재시도 안내 | L1148 |

### 6.4 코드명 없이 HTTP 상태만 정해진 오류 (PRD 본문)
코드명은 PRD에 없다. 매핑은 §9에 미결로 둔다.

| 상황 | HTTP | 출처 | 소유 문서 |
|---|---|---|---|
| 시각 입력에 오프셋 없음 | 422 | L1129 | 00 §5.2 |
| 동시 수정 충돌 | 409 | L212 | 00 §4 |
| 다른 테넌트/프로젝트 객체 | 404 | L182 | 00 §5.3 |
| 유효 주체의 금지 행위 | 403 | L182 | 00 §5.3 |
| 열린 초안이 있을 때 수동 공지·정정 브리핑 생성 | 409 | L252, L1112, L1195 | → 30 |
| `briefing_days` 중복 | 422/400 | L1123, L1167 | → 20 |
| 미등록 `consent_version` | 422 | L307, L1236 | → 50 |
| 다른 승인 제출(이미 처리된 승인과 다른 제출) | 409 | L310 | → 50 |
| PDF pending/failed 상태에서 PDF 조회 | 409 | L1243 | → 50 |
| PAUSED에서 승인·반려·APPROVE OTP 발급 | 409 `STATE_CONFLICT` | L1247 | → 50 |
| 웹훅 잘못된 서명 | 401 | L1277 | → 60 |
| 웹훅 일시 DB 장애 | 503 | L1277 | → 60 |
| `/health/ready` 필수 연결 실패 | 503 | L1279 | → 60 |
| 보안 rate limit 초과 | 429 | L1338 | 00 §7 |
| Redis 장애 시 공개 mutation·AI·OTP | 503(fail-closed) | L1338 | 00 §7 |

### 6.5 DB 수준 예외 (API 코드 아님)
- 불변 증빙 변경 시 `RAISE EXCEPTION 'immutable evidence: %' USING ERRCODE='23514'` (PRD §6.2 L1005) → `docs/02_db_core.md` §4. API 오류 코드 매핑은 §9 미결.
- 작업·외부 연동 오류 코드 컬럼: `jobs.error_code`(L923), `issue_operations.last_error_code`(L778), `pdf_artifacts.last_error_code`(L881). 값 목록은 PRD에 없다(§9).

---

## §7 운영 한도 (PRD §8.3 초기 베타 정책)

| 대상 | 한도/정책 | 근거 |
|---|---|---|
| Public GET | IP 60/min, project 300/min (신뢰 proxy만 IP 추출) | (PRD §8.3 L1330) |
| 접수·업로드 | IP 10/h, 프로젝트 30/h, workspace 50/day, project 동시 intake 5; 접수와 AI 제한 분리 | (PRD §8.3 L1331) |
| AI 호출 | workspace 30 호출/day, 300/month(KST), 프로젝트 동시 1 | (PRD §8.3 L1332) |
| AI 토큰 | 입력 최대 8,000 tokens / 출력 최대 1,500; 모델 토크나이저로 계산. 계약 기준선이 잘릴 경우 명시적 검색/부분 근거 및 NEEDS_CLARIFICATION, 무음 절단 금지 | (PRD §8.3 L1332) |
| 비용 | workspace 월 5 USD 및 전체 베타 월 50 USD(초기 설정값, 실측 후 조정). 실제 모델 단가 구성 관리, `ai_runs` 원장에 microUSD 저장. 예상 최대비용을 호출 전 원자적으로 예약. 전체 베타 한도는 전역 advisory transaction lock, workspace lock과 순서 일관(전역→workspace) | (PRD §8.3 L1333) |
| 실패 차감 | 호출 전 예약 → 실제 사용량 정산, 실패/UNKNOWN은 실제 또는 예약 상한 보수 차감, provider 대사 후 정정. 로컬 검증 실패/캐시 결과는 외부 호출 미발생이면 미차감 | (PRD §8.3 L1334) |
| 첨부 | PNG/JPEG/WebP만(서명 PNG), 5MiB×3, 픽셀 최대 20MP, magic byte 확인·디코딩/재인코딩/EXIF 제거·스캔; SVG/PDF/압축 파일 금지. 프로젝트 총 첨부 저장량 100MiB(서명/PDF는 별도 용량). 개발 중 악성코드 스캔 인터페이스 우선, S6 출시 게이트 전 실제 스캔 구현 및 T16 검증 필수 | (PRD §8.3 L1335) |
| OTP | §4.2 프로젝트/이메일/IP 합산 및 시도 제한. 공급자 quota 별도 | (PRD §8.3 L1336); 수치 → `docs/10_auth_tenant.md`·`docs/50_review_signoff.md` (PRD §4.2 L194) |

한도 초과 처리 원칙:
- 한도 초과는 메시지 접수 자체를 AI budget 때문에 막지 않는다(보안 rate limit 초과는 429) (PRD §8.3 L1338).
- 비AI 접수/수동 브리핑·판정·회신 경로를 제공한다 (PRD §8.3 L1338).
- **Redis 장애 시 공개 mutation·AI·OTP는 fail-closed/503**, 읽기 API는 DB 권한 검증과 edge 제한 하에 제공 가능 (PRD §8.3 L1338).
- AI 원가 예약 트랜잭션(TX13) → `docs/02_db_core.md` §6, `ai_runs` → `docs/70_ai_pipeline.md`.
- 평가셋·출시 목표 → `docs/70_ai_pipeline.md`.

---

## §8 고객 문구 원칙

→ `docs/80_ui_common.md` §3

---

## §9 미결·PRD 불명확

### 9.1 개정 결정 D01~D10 본문 반영 확인 (00 소유 범위: §0)
| ID | 본문 반영 확인 위치 | 결과 |
|---|---|---|
| D01 | L188~L194(포털·receipt·OTP), L282(무로그인 접수), L1257~L1267(포털 API) | 반영 확인 |
| D02 | L72, L220~L223 | 반영 확인 |
| D03 | L190~L191 | 반영 확인 |
| D04 | L238~L239, L285 | 반영 확인 |
| D05 | L241(완료율 산식은 §5.1에 있음) | D05 적용 위치는 "§5.2"(L23)이나 산식 본문은 §5.1 L241에 있다. 적용 위치 표기 불일치 (OI-048) |
| D06 | L307~L313 | 반영 확인 |
| D07 | L73, L1311~L1314 | 반영 확인 |
| D08 | L76, L83, L1487~L1502 | 반영 확인 |
| D09 | L74, L248 | 반영 확인 |
| D10 | L70~L71, L1444 | "핵심 4루프"(L28)가 §2.1의 M0~M5(L57~L64) 중 어느 4개인지 본문에 없다 → `docs/01_architecture.md` §6 (OI-047) |

### 9.2 PRD 모순·누락·모호
1. PRD L1134 vs L1143: 오류 형식 예시 코드 `REVIEW_VERSION_CONFLICT`가 §7.1 HTTP 표에 없다. HTTP 상태와 `VERSION_CONFLICT`와의 관계가 정해지지 않았다. (OI-025)
2. PRD L1139 vs L1146 (및 L1123): 400 `INVALID_INPUT`과 422 `VALIDATION_ERROR`의 구분 기준이 없다. `briefing_days` 중복은 "422/400"(L1123)으로 둘 중 하나가 정해지지 않았다. (OI-026)
3. PRD L1129: 오프셋 없는 시각 입력은 422로 정해졌으나 코드명(`VALIDATION_ERROR`인지)은 미표기. (OI-026)
4. PRD L252/L1195: 열린 초안 시 409의 코드명 미정(`STATE_CONFLICT` 여부). (OI-027)
5. PRD L307/L1236: 미등록 `consent_version` 422의 코드명 미정. (OI-001)
6. PRD L310: 이미 처리된 승인과 다른 제출의 409 코드명 미정(`IDEMPOTENCY_CONFLICT`/`STATE_CONFLICT` 중 무엇인지). (OI-027)
7. PRD L1243: PDF pending/failed 409의 코드명 미정. (OI-027)
8. PRD L1277: 웹훅 401(잘못된 서명)·503(DB 장애)의 코드명 및 응답 body 형식 미정. (OI-033)
9. PRD L1338: Redis 장애 503의 코드명 미정(`PROVIDER_UNAVAILABLE` 사용 여부). (OI-033)
10. PRD L194 vs L1139: OTP 만료·5회 초과·재사용 시 오류 코드가 각각 정해지지 않았다(`INVALID_OTP` 400만 존재). 재발송 60초/시간당 3회 초과 시 `RATE_LIMITED` 사용 여부 미정. (OI-028)
11. PRD L1144: "익명 비밀 불일치는 동일 일반 오류"의 구체 HTTP·코드가 미정. (OI-029)
12. PRD L1147 vs L1338·L1204: `AI_BUDGET_EXCEEDED`(429)를 반환하는 엔드포인트가 정해지지 않았다. L1338은 AI budget으로 접수를 막지 않고, L1204는 generate-draft가 AI 한도 시 수동 draft를 반환한다고 하여 429를 쓰는 경로가 불명확. (OI-030)
13. PRD L1335 vs L1145: magic byte 불일치·20MP 초과·프로젝트 총 100MiB 초과 각각이 413/415/기타 중 무엇인지 미정. (OI-031)
14. PRD L1005: DB 불변 예외(ERRCODE 23514) 및 role 부재 오류가 API에서 어떤 HTTP·코드로 변환되는지 미정. (OI-032)
15. PRD L163·L778·L881·L923: 작업/Issue/PDF `error_code` 값 목록이 없다. (OI-032)
16. PRD L1134: `retryable` 값을 코드별로 어떻게 정하는지, `request_id` 생성·전파 방식 미정. (OI-034)
17. PRD L212 vs L1129: "모든 변경"/"mutating 요청"에 `Idempotency-Key` 필수라고 하나, `Idempotency-Key` 누락 시 응답(HTTP·코드)이 없다. OAuth callback(GET), 웹훅, `session/exchange`, `logout`에 적용되는지 불명확. (OI-036)
18. PRD L212·L1129·L1178·L1197·L1239: 동시성 검증 수단이 `expected_version`, If-Match, ETag(L1178 "예상 revision(ETag)"), `expected_revision`, `expected_hash`로 혼재. 헤더/본문 중 어디로 받는지 통일 규칙 없음. (OI-037)
19. PRD L953: `scope_key` 구성 형식이 "서버 구성"으로만 되어 있고, `operation` 값 목록도 없다. `expires_at` 값은 L1123 "24h"에 따르는 것으로 해석되나 DDL에 기본값 없음. (OI-038)
20. PRD L1129: 페이지네이션 요청/응답 파라미터명(cursor, limit 등)과 202 응답 body 형식(`job_id` vs 상태 URL 필드명)이 미정. (OI-039)
21. PRD L1330~L1331: Public GET 외의 공개 mutation(`session/exchange`, `claim`, `submit`, `signature` 등)과 Owner API의 rate limit 값이 없다. "접수·업로드"가 하나의 카운터를 공유하는지 불명확. (OI-009)
22. PRD L1335 vs L309: 서명 PNG 최대 1MiB(L309)는 §8.3 첨부 행에 없다. "서명/PDF는 별도 용량"의 값이 없다. 20MP 한도가 서명에도 적용되는지 불명확. (OI-031)
23. PRD L1338: Redis 장애 시 읽기 API의 "edge 제한" 수치·구성이 없다. (OI-009)
24. PRD L71 vs L1164: "새 활성 프로젝트 생성은 이전 프로젝트 종료/보관 후 가능"(L71)이 DRAFT 생성 자체를 막는지, 활성화(ACTIVE 전이)만 막는지 불명확(DDL 부분 UNIQUE는 ACTIVE/PAUSED만, L462~L465). `LIMIT_ACTIVE_PROJECT`가 반환되는 엔드포인트도 미표기 → 20에서 확정 필요. (OI-002)
25. PRD 외부 문서 참조(미확인): `PRD_REVIEW_V2.md`(L3, L5, L11, L151, L1605), `work/DECISIONS.md`(L11), `saas_prd_and_architecture.md`(L5, L1603), `QuietBridge_1차_설계_검수.xlsx`(L5, L1604). 열람하지 않았다. (OI-049)
