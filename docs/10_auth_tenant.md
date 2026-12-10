# 인증·인가·테넌트 — 개발자 OAuth/세션, 워크스페이스, 포털 토큰/세션

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §4.1(L168~L182), §4.2(L184~L194), §6.2 해당 테이블(L377~L419, L468~L493), §6.3 TX02(L1109), §7.2 해당 행(L1150~L1160, L1181~L1183), §7.6 해당 행(L1245~L1252), §9.1 로그인(L1346), §10.2 해당 행(L1422~L1423), §11.1 T01~T03(L1461~L1463), §13 AUTH 항목(L1526~L1550)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

**다루는 PRD 절**: §4.1 권한 매트릭스·스코프 조회 규칙, §4.2 개발자 OAuth/세션·포털 링크/토큰/세션·요청 receipt 공통 규칙·검수 OTP 공통 규칙(PRD 공통 계약 §4.1: OTP 흐름 자체는 `docs/50_review_signoff.md`), 관련 테이블 7개, 인증·워크스페이스·포털 토큰·포털 세션 엔드포인트 11개.

**모듈 경계**(PRD §3.2 L133, L136): `backend/app/core/`의 `auth`, `scope`, `crypto` 및 `api/v1/`의 `auth`, `workspaces`. 프로젝트·GitHub 설치 흐름은 `docs/20_github_project_baseline.md`, 요청 receipt 엔드포인트는 `docs/40_request_scope.md`, OTP 발급·승인·다운로드 흐름은 `docs/50_review_signoff.md`, 계정 삭제 요청·보존은 `docs/90_security_privacy_ops.md`.

**주체(PRD §4.1 L170)**

| 용어 | 의미 | 근거 |
|---|---|---|
| Owner | GitHub 로그인한 개발자. 사용자당 워크스페이스 1개, 1인 운영 | L49, L70, L1152 |
| Visitor | 프로젝트 공용 링크로 portal session을 가진 고객 | L50, L170, L1247 |
| Requester | Visitor + 해당 요청 receipt grant | L170, L193, L1247 |
| Approver | Visitor + 해당 검수 버전 지정 이메일 OTP 인증 | L51, L170, L194 |
| Worker | DB 작업의 scope를 재검증하는 백그라운드 처리 주체 | L170, L182 |

**용어**: dev session(개발자 opaque 세션), portal token(프로젝트 공용 링크 비밀, `#t=`), portal session(토큰 교환으로 성립한 프로젝트 세션), receipt(요청별 비밀, `#r=`), request grant(portal session에 등록된 요청 조회권), OTP challenge(검수 이메일 인증 시도).

## §2 DB

소유 테이블 7개. DDL은 PRD §6.2 원문 그대로다. DOMAIN(`sha256_hex`, `nonempty_text`)과 trigger 함수 → `docs/02_db_core.md` §3·§4.

### §2.1 users (PRD L377~L384)

```sql
CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  github_user_id bigint NOT NULL UNIQUE,
  email text NOT NULL, -- primary·verified 연락용 이메일; 계정 식별·병합에 사용 금지
  name nonempty_text NOT NULL,
  disabled_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

### §2.2 beta_allowlist (PRD L385~L387)

```sql
CREATE TABLE beta_allowlist (
  github_user_id bigint PRIMARY KEY
);
```

- 등록은 내부 CLI로만 한다(PRD §7.7 L1281) → `docs/60_files_jobs_webhook.md` §3.

### §2.3 workspaces (PRD L389~L396)

```sql
CREATE TABLE workspaces (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_user_id uuid NOT NULL UNIQUE REFERENCES users(id),
  name nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deletion_requested_at timestamptz
);
```

- `updated_at`은 `touch_updated_at` trigger 대상(PRD L992) → `docs/02_db_core.md` §4.1.
- `deletion_requested_at`의 기록 흐름 → `docs/90_security_privacy_ops.md` §3.

### §2.4 dev_sessions (PRD L397~L406)

```sql
CREATE TABLE dev_sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES users(id),
  secret_hash sha256_hex NOT NULL UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now(),
  last_seen_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  CHECK (expires_at > created_at)
);
```

### §2.5 oauth_attempts (PRD L407~L419)

```sql
CREATE TABLE oauth_attempts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  state_hash sha256_hex NOT NULL UNIQUE,
  browser_binding_hash sha256_hex NOT NULL,
  purpose text NOT NULL CHECK (purpose IN ('LOGIN','INSTALL')),
  user_id uuid REFERENCES users(id),
  workspace_id uuid REFERENCES workspaces(id),
  verifier_ciphertext bytea, -- short-lived PKCE verifier, where supported
  expires_at timestamptz NOT NULL,
  consumed_at timestamptz,
  CHECK ((purpose='LOGIN' AND user_id IS NULL AND workspace_id IS NULL)
      OR (purpose='INSTALL' AND user_id IS NOT NULL AND workspace_id IS NOT NULL))
);
```

- `purpose='INSTALL'` 행은 GitHub App 설치 흐름(PRD §5.1 L221)에서 쓰이며 흐름은 `docs/20_github_project_baseline.md` §3 소유.

### §2.6 portal_tokens (PRD L468~L480)

```sql
CREATE TABLE portal_tokens (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  token_hash sha256_hex NOT NULL UNIQUE,
  token_prefix text NOT NULL CHECK (length(token_prefix)<=12),
  ciphertext bytea NOT NULL, -- nonce, encrypted DEK, ciphertext/tag envelope
  kms_key_version text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  UNIQUE (project_id,id), CHECK (expires_at>created_at)
);
CREATE UNIQUE INDEX uq_portal_current ON portal_tokens(project_id) WHERE revoked_at IS NULL;
```

### §2.7 portal_sessions (PRD L481~L493)

```sql
CREATE TABLE portal_sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  token_id uuid NOT NULL,
  secret_hash sha256_hex NOT NULL UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now(),
  last_seen_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  UNIQUE (project_id,id),
  FOREIGN KEY (project_id,token_id) REFERENCES portal_tokens(project_id,id),
  CHECK (expires_at>created_at)
);
```

### §2.8 상태와 전이

PRD §4.3 상태 전이표(L198~L210)에는 이 문서 소유 엔터티의 상태 enum이 없다. 상태는 컬럼으로 판정한다.

| 엔터티 | 유효 조건 | 무효화 사유 | 근거 |
|---|---|---|---|
| dev_sessions | `revoked_at IS NULL`, 12h idle·7d absolute 이내 | 로그아웃/계정 탈퇴 즉시 철회, 만료 | L186 |
| oauth_attempts | `consumed_at IS NULL`, `expires_at` 이전(10분) | 사용(일회용), 만료 | L186, L416 |
| portal_tokens | `revoked_at IS NULL`, `expires_at` 이전(발급 후 90일) | 회전·폐기, 만료, 보존 종료 | L191~L192 |
| portal_sessions | `revoked_at IS NULL`, idle 24h·absolute 7d 이내, 연결 token 유효 | 토큰 회전·폐기, 로그아웃, 만료 | L191~L192 |

- 프로젝트당 `revoked_at IS NULL`인 token은 최대 1개(`uq_portal_current`, L480; TX02 L1109).
- `expires_at`과 `last_seen_at`의 idle/absolute 대응 방식은 PRD에 명시되지 않음 → §6-6.

### §2.9 관련 트랜잭션

- TX02 링크 회전/폐기 — 이 문서 소유(원문 → `docs/02_db_core.md` §6). 규칙: project lock, 이전 token 폐기·session/OTP revoke, 새 암호문/hash insert, 유효 token 1개(L1109).
- TX01 활성화 시 token 발행 원자 처리 → `docs/20_github_project_baseline.md`(L1108).
- 보존·정리: OAuth state 10분/사용 후 삭제, dev/portal session 만료·철회 후 7일 내 purge(PRD §10.2 L1422~L1423) → `docs/90_security_privacy_ops.md`.

## §3 API

base `/api/v1`. `W`=`/app/workspaces/{wid}`, `P`=`/app/projects/{pid}`, `Q`=`/portal/{public_id}`. 공통 규약(Idempotency-Key, CSRF·Origin, no-store, 시간 형식, 오류 형식) → `docs/00_common.md` §5·§6. 오류 열의 공통 코드는 PRD §7.1 표(L1137~L1148) 기준이며, PRD가 엔드포인트별로 정하지 않은 코드는 "미정"으로 둔다.

### §3.1 엔드포인트

| Method | Path | 권한 | 입력 | 동작 | 성공 응답 | 오류(HTTP·코드) |
|---|---|---|---|---|---|---|
| GET | `/auth/github/login` | 비인증 | PRD 미정(§6-3) | OAuth state(256bit) 발급, 브라우저/시도 바인딩, 10분·일회용, 지원 시 PKCE(S256); `oauth_attempts`(purpose=LOGIN) 저장 후 GitHub로 리다이렉트 (L186, L411, L1156) | 302 (L1156) | 미정(PRD 근거 없음) |
| GET | `/auth/github/callback` | 일회용 state | `code`, `state` (L1157) | state 검증·소비, code 재사용 금지; 불변 GitHub user ID로 식별; primary·verified 이메일 확인(없으면 거부); `beta_allowlist` 확인; 초기 workspace 생성(동시·중복 로그인은 UNIQUE(owner_user_id)로 기존 사용); 임시 user access token 폐기; dev session 발급 (L186, L1157) | 303 + cookie (L1157) | 로그인 거부 시 HTTP·코드 미정(§6-2) |
| POST | `/auth/logout` | Owner(dev session) + CSRF·Origin | 없음 | 현재 dev session 폐기(`revoked_at`) (L186, L1158) | 204 (L1158) | 401 SESSION_REQUIRED/SESSION_EXPIRED, 403 CSRF_INVALID (L1140~L1141) |
| GET | `/app/me` | Owner | 없음 | 로그인 정보·소유 workspace 목록·csrf·beta 한도 반환 (L1159) | 200 (L1159) | 401 SESSION_REQUIRED/SESSION_EXPIRED (L1140) |
| GET | `/app/workspaces/{wid}` | Owner(자기 것만) | 없음 | workspace name 조회 (L1160, L172) | 200 (L1160) | 401 (L1140), 404 NOT_FOUND(다른 테넌트, L182, L1142) |
| PATCH | `/app/workspaces/{wid}` | Owner(자기 것만) + CSRF·Origin | `name` (L1160) | workspace name 수정 (L1160) | 200 (L1160) | 401, 403 CSRF_INVALID, 404 NOT_FOUND, 422 VALIDATION_ERROR (L1140~L1146); 동시성 코드 미정(§6-8) |
| POST | `/app/projects/{pid}/portal-token/copy` | Owner(자기 프로젝트) + CSRF·Origin | 없음 | 현재 token 암호문 KMS 복호화, 감사 기록, no-store 응답 (L190, L1181) | 200 `{url}` (L1181) | 401, 403, 404 (L1140~L1142); KMS unavailable 시 "기존 링크 복구/공유 실패 안내"(L190) — 코드 미정(§6-11) |
| POST | `/app/projects/{pid}/portal-token/rotate` | Owner(자기 프로젝트) + CSRF·Origin | 없음 | TX02: project lock, 이전 token revoked, 해당 portal session·OTP challenge 철회, 새 256bit 비밀 생성, hash+KMS envelope 암호문 insert; KMS 복구 전에는 회전 불가 (L190~L191, L1109, L1182) | 200 새 `url` (L1182) | 401, 403, 404 (L1140~L1142); KMS unavailable 코드 미정(§6-11) |
| POST | `/app/projects/{pid}/portal-token/revoke` | Owner(자기 프로젝트) + CSRF·Origin | 없음 | 토큰·세션·OTP 폐기 (L1183, L180) | 204 (L1183) | 401, 403, 404 (L1140~L1142) |
| POST | `/portal/{public_id}/session/exchange` | token secret(신규 세션이라 CSRF 없음; same-origin Origin 확인 + JSON Content-Type 강제) | body의 token secret, UUID 공개 식별자 (L1251) | 비밀 hash 대조, token 활성·만료·폐기 확인, project 바인딩 portal session 발급(쿠키 경로 `/api/v1/portal/{public_id}`), CSRF 반환 (L188, L192, L1129, L1251) | 200 cookie + csrf (L1251) | 410 LINK_EXPIRED(유효 권한에서 만료 확인 시); 익명 비밀 불일치는 동일 일반 오류(코드 미정) (L1144, §6-12) |
| POST | `/portal/{public_id}/session/logout` | Visitor + CSRF·Origin | 없음 | 현재 portal session 폐기 (L1252) | 204 (L1252) | 401 SESSION_REQUIRED/SESSION_EXPIRED, 403 CSRF_INVALID (L1140~L1141) |

- 모든 mutating 요청은 `Idempotency-Key`(UUID) 필요(L1129) → `docs/00_common.md` §5. 회전처럼 비밀을 재응답해야 하는 멱등 결과는 `idempotency_records.result_secret_ciphertext`의 단기 envelope로 보관(L958, L1123) → `docs/00_common.md` §4.
- 인증 응답·포털 응답은 `Cache-Control: no-store`(L192, L1129).

### §3.2 DTO 필드

PRD가 이름을 정한 필드만 적는다. 그 밖의 응답 필드 이름은 `미정(PRD 근거 없음)`.

| 엔드포인트 | 방향 | 필드 | 규칙 | 근거 |
|---|---|---|---|---|
| GET `/auth/github/callback` | 쿼리 | `code`, `state` | state는 일회용·10분 | L186, L1157 |
| GET `/app/me` | 응답 | (이름 미정) 로그인 정보, 소유 workspace 목록, csrf, beta 한도 | 세부 필드명 미정(§6-7) | L1159 |
| GET/PATCH `W` | 응답/입력 | `name` | `nonempty_text` | L392, L1160 |
| POST `P/portal-token/copy` | 응답 | `url` | `/p/{public_id}#t={secret}` 형식 | L188, L1181 |
| POST `P/portal-token/rotate` | 응답 | `url` | 새 링크 | L1182 |
| POST `Q/session/exchange` | 입력 | token secret(키 이름 미정) | 256bit CSPRNG 비밀, 로그 기록 금지 | L188, L1251 |
| POST `Q/session/exchange` | 응답 | csrf(키 이름 미정) | 이후 portal mutation에 필수 | L1129, L1251 |

### §3.3 비즈니스 규칙

**R1 권한 매트릭스**(PRD §4.1 L170~L180 원문 표):

| 기능 | Owner | Visitor(프로젝트 링크) | Requester(해당 요청 조회권) | Approver(해당 검수 OTP) | Worker |
|---|---|---|---|---|---|
| 워크스페이스/설정/삭제 | 자기 것만 | — | — | — | 지정 작업만 |
| GitHub 연결, 계약 기준선/비공개 항목 | 읽기/변경 | — | — | — | 지정 작업 |
| 공개 포털/발행 브리핑/현재 검수 버전 | 자기 프로젝트 | 읽기 | 프로젝트 세션 필요 | 프로젝트 세션 필요 | 필요한 데이터만 |
| 요청 접수/첨부 | 수동 접수 대행 가능 | 신규 접수 | 해당 요청만(조회권 + 프로젝트 세션) | Visitor와 동일 | 지정 처리 |
| 원문·첨부·AI 판정 | 자기 프로젝트 | — | 조회권으로 해당 요청 원문/공개 요약만(첨부는 개발자 전용) | — | 지정 처리 |
| 최종 판정/공식 회신/Issue 생성 | 자기 프로젝트 | — | 자신의 공개 회신만 | — | 승인된 작업만 |
| 검수 반려/승인 | 요청/철회 | 검수 항목 열람 | — | 해당 버전만(신선한 인증) | 생성/발송만 |
| 증빙 PDF | 해당 프로젝트 | — | — | 해당 승인자 재인증(다운로드 목적) | 생성만 |
| 포털 회전/폐기 | 가능 | — | — | — | 만료·정리 |

**R2 스코프 조회**(PRD L182):
1. 모든 URL ID는 인증 주체의 workspace/project 하위에서 조회한다(`WHERE workspace_id=:ws` 또는 `project_id=:pid`와 상위 관계 조인). (L182)
2. 부모→자식 소속 확인 및 복합 FK를 함께 적용한다. (L182)
3. 다른 테넌트 또는 다른 프로젝트 객체는 404, 유효 주체의 금지 행위는 403. (L182)
4. Worker는 DB 작업의 scope를 재검증하고 클라이언트가 지정한 scope를 신뢰하지 않는다. (L182)
5. 서비스 운영자 접근은 break-glass 승인·시간제한·감사, 일반 제품 관리자 UI 없음. (L182)
6. API 권한은 서버에서 강제하며 화면 숨김을 접근 통제 수단으로 쓰지 않는다(L14). 일반 앱 role은 임의 project_id를 바인딩할 수 없도록 인증 컨텍스트에서 scope를 생성한다(L1123).
7. 404 응답은 존재 여부·다른 테넌트를 구분하지 않는다(L1142).

**R3 개발자 OAuth·세션**(PRD L186):
1. GitHub App 사용자 인증(OAuth 웹 흐름). 계정 식별은 불변 GitHub user ID(`users.github_user_id`). (L186)
2. OAuth state 256bit, 세션/시도에 바인딩, 10분·일회용, 지원되는 PKCE(S256) 사용. callback의 code 재사용 금지. (L186)
3. primary·verified 이메일을 확인해 연락용으로 저장. 이메일은 계정 식별·병합에 사용하지 않는다. 별도 이메일 검증 경로는 구현하지 않으며 검증 이메일이 없으면 로그인 거부 및 안내. (L186)
4. `beta_allowlist`의 GitHub user ID로 허용 여부 확인. (L186)
5. 임시 GitHub user access token은 설치 권한 확인 후 폐기(보관 필요 시 KMS 암호화·최소 수명, 로그 금지). 운영 API는 installation token 사용. (L186)
6. JWT가 아닌 폐기 가능한 opaque 세션: 랜덤 256bit, DB에는 SHA-256만 저장, 쿠키 HttpOnly/Secure/SameSite=Lax, 12h idle/7d absolute. (L186)
7. 로그아웃/계정 탈퇴 즉시 철회. (L186)
8. 상태 변경은 Origin allowlist 및 CSRF 토큰(세션 바인딩) 확인. GET은 조회 전용이며 OAuth callback만 일회용 state 확인 후 로그인 성립. (L186)
9. 사용자당 워크스페이스 1개, Owner 1명, 멤버/초대 API 없음(L70, L1152).

**R4 포털 링크·토큰**(PRD L188~L191):
1. 공개 URL `/p/{public_id}#t={secret}`. `public_id`는 식별자(UUID)이지 권한이 아니다. 비밀은 256bit CSPRNG. (L188)
2. SPA가 fragment 비밀을 same-origin POST `/api/v1/portal/{public_id}/session/exchange` body로 전달하고 `history.replaceState`로 fragment를 제거한다. (L188)
3. 페이지 GET은 프로젝트 데이터를 제공하지 않고 공용 OG 문구만 제공한다. (L188)
4. 카톡 인앱 fragment 보존 실패 시 복사 링크 직접 입력 또는 비밀 붙여넣기 UI. 쿼리스트링 fallback 금지. (L188)
5. 웹 서버·APM body 수집 금지, TLS 필수, 요청 body의 secret을 클라이언트/서버 로그에 기록하지 않는다. (L188)
6. 저장: 해시(`token_hash`)와 별도 KMS envelope 암호문(`ciphertext`, `kms_key_version`). Owner의 명시적 '링크 복사' POST에서만 복호화, 감사 기록, no-store 응답. 일반 프로젝트 GET에는 prefix/활성 여부만 반환(→ `docs/20_github_project_baseline.md` §3 GET `P`). (L190)
7. KMS unavailable이면 기존 링크 복구/공유 실패 안내, 회전은 KMS 복구 후. (L190)
8. 프로젝트 행 잠금으로 활성 token 1개. 회전 시 이전 token revoked + 해당 portal session/OTP challenge 철회 후 새 token 발행. 매 요청 DB 토큰 상태 확인으로 즉시 차단. (L191)
9. in-flight mutation은 프로젝트 행 잠금 후 재검증; 회전 commit 이후 이전 토큰으로 업무 변경 불가. (L191)
10. 승인 기록과 요청 receipt 자체는 회전으로 삭제되지 않는다. (L191)
11. 최초 token은 프로젝트 활성화 시 발급(L222, L1168, TX01) → `docs/20_github_project_baseline.md`.

**R5 포털 세션**(PRD L192):
1. 256bit opaque, hash 저장, 쿠키 경로 `/api/v1/portal/{public_id}`, 개발자 쿠키와 다른 이름, idle 24h/absolute 7d, token과 project에 바인딩. (L192)
2. CSRF/Origin 검증. 신규 exchange는 same-origin Origin 확인과 JSON Content-Type 강제, 세션 성립 후 CSRF 반환(L1129).
3. token 자체 만료 90일(Owner 재발급 필요). 완료/보관 프로젝트는 읽기 전용. Owner 폐기 또는 보존 종료 시 차단. (L192)
4. 응답 헤더: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`. 제3자 분석/광고/외부 이미지 금지. (L192)
5. 이미 다운로드한 파일·복사된 텍스트는 회수 불가. (L192)
6. 프로젝트 상태별 포털 허용 범위(PAUSED·COMPLETED·ARCHIVED, L200, L1247)는 각 기능 소유 문서에서 정한다.
7. 포털 API는 프로젝트 DB ID 대신 공개 ID(`public_id`)로 조회한다. 공개 프로젝트 목록은 없다. (L1247)

**R6 요청 receipt 공통 규칙**(PRD L193; 엔드포인트 intake·claim·rotate-receipt는 `docs/40_request_scope.md` §3):
1. 접수 시작 시 `request_id`와 독립 256bit receipt secret 발급, 해시(`client_requests.receipt_hash`) 저장. `/p/{public_id}/requests/{rid}#r={secret}`로 1회 표시 및 복사. (L193)
2. 브라우저는 receipt를 교환해 현재 portal session에 해당 요청 grant(`request_grants`)를 등록. 이후 조회에는 portal session과 grant 두 권한 모두 필요. (L193)
3. 다른 기기에서는 새 공용 포털 링크를 먼저 열고 receipt 링크를 사용. (L193)
4. 토큰 회전으로 기존 session grant 무효화, receipt secret은 신규 활성 포털 세션에서 재교환 가능. (L193)
5. 조회/변경 시 grant의 `receipt_hash_at_grant`와 현재 `receipt_hash` 및 폐기 상태(`receipt_revoked_at`)를 매번 비교. (L193)
6. 분실 시 Owner가 신원을 자체 확인한 후 기존 receipt 폐기·재발급, 직접 전달(감사). 공개 목록 없음. (L193)
7. 공유 receipt 링크 소지자는 그 요청을 조회할 수 있다는 안내 필수. 민감 첨부 및 내부 판정은 포함하지 않는다. (L193)
8. 접수 중 취소/만료 후 receipt 무효. (L193)

**R7 검수 OTP 공통 규칙**(PRD L194; 발급·승인·반려·다운로드 흐름은 `docs/50_review_signoff.md`):
1. 지정 이메일은 외부에 마스킹해 표시. (L194)
2. 6자리 CSPRNG 코드, 서버 pepper HMAC 저장(`otp_challenges.code_hmac`), 10분·최대 5회 시도. (L194)
3. 재발송 60초 간격 및 시간당 3회/프로젝트·이메일·IP 제한(§8.3 L1336 "합산"). 사용자 재발송은 새 challenge 발급 및 이전 challenge 무효화이며 60초·시간당 3회 한도를 공유한다. 발송 작업 재시도와 구분한다(L162).
4. project/session/review/목적(APPROVE, DOWNLOAD)/이메일에 바인딩. (L194)
5. APPROVE 검증은 승인·반려 트랜잭션 안에서 단일 사용. DOWNLOAD는 인증 후 해당 session의 10분 다운로드 grant(승인자 이메일 당시 스냅샷 일치). (L194)
6. 별도 승인 로그인 없음. 토큰 회전/지정자 변경/검수 철회 시 challenge 폐기. (L194)
7. 사서함 소유 확인일 뿐 계약상 권한은 Owner가 지정·확인한다. (L194)
8. OTP 포함 요청의 멱등 hash는 서버 비밀키 HMAC-SHA256, 평문·단순 OTP hash 저장 금지(L212).

## §4 화면

PRD §9.1 표(L1363~L1376)에는 로그인·랜딩 화면 경로가 없다. 흐름도(L1346)의 `GitHub 로그인 → Owner 대시보드`만 있다.

| 화면 | 경로 | 대상 | API | 필수 UX 상태 | 근거 |
|---|---|---|---|---|---|
| GitHub 로그인 | 미정(PRD 근거 없음, §6-1) | Owner | GET `/auth/github/login`, GET `/auth/github/callback` | 검증 이메일 없음·beta 미허용 시 로그인 거부 및 안내; 성공 시 Owner 대시보드(`/app`, `docs/20_github_project_baseline.md` §4)로 이동 | L186, L1346, L1157 |
| 랜딩 | PRD에 없음 | — | — | `미정(PRD 근거 없음)` | — |

포털 진입 동작(화면 `/p/{public_id}` 자체는 `docs/20_github_project_baseline.md` §4 소유):
- SPA는 URL fragment `#t=` 비밀을 읽어 exchange POST로 보내고 fragment를 제거한다(L188).
- fragment 보존 실패 시 복사 링크 직접 입력 또는 비밀 붙여넣기 UI를 제공하고 쿼리스트링 fallback을 쓰지 않는다(L188).
- 링크 만료/재발급 요청 안내 상태는 `/p/{public_id}` 화면 소유 문서(`docs/20_github_project_baseline.md` §4)에서 표시한다(L1372).
- 포털 링크 복사/회전 확인 UX는 `/app/projects/{pid}` 화면(`docs/20_github_project_baseline.md` §4, L1367), 로그아웃 메뉴는 `/app/settings`(`docs/90_security_privacy_ops.md` §4, L1371).
- 공통 UI·문구 → `docs/80_ui_common.md`.

## §5 검증 기대값

### T01 — 테넌트 격리(PRD L1461)
1. Owner A의 dev session으로 B의 `GET /app/workspaces/{B wid}`, `PATCH` 동일 경로 → 404 NOT_FOUND, B 데이터 변경 없음(L182, L1142).
2. Owner A의 dev session으로 B 프로젝트의 `POST /app/projects/{B pid}/portal-token/copy|rotate|revoke` → 404, B의 `portal_tokens`·`portal_sessions` 행 변화 없음(L182).
3. A 프로젝트 portal session 쿠키로 B 프로젝트 `public_id`의 portal API 호출 → 거부(세션은 token·project에 바인딩, L192). B 데이터 미노출.
4. A의 receipt·OTP로 B 요청·검수 조회·변경 → 거부(receipt grant·OTP는 project/session에 바인딩, L193~L194). 상세 → `docs/40_request_scope.md` §5, `docs/50_review_signoff.md` §5.
5. 복합 FK 교차 INSERT: `portal_sessions(project_id=B, token_id=A의 token)` INSERT → FK 위반으로 실패(L491).
6. milestones expected_version 충돌 → `docs/20_github_project_baseline.md` §5. API `+09:00` 출력·오프셋 없는 입력 422 → `docs/00_common.md` §5.

### T02 — OAuth·세션(PRD L1462)
1. 변조된 state로 callback → 로그인 불성립, dev session·cookie 미발급(L186).
2. 이미 `consumed_at`이 설정된 state 재사용 → 거부. 같은 code 재사용 → 거부(L186).
3. 다른 브라우저(`browser_binding_hash` 불일치)에서 callback → 거부(L186, L410).
4. 발급 10분 경과 state → 거부(L186).
5. dev session 쿠키로 `POST /auth/logout`을 CSRF 토큰 없이 또는 허용되지 않은 Origin으로 호출 → 403 CSRF_INVALID(L186, L1141).
6. 로그아웃(204) 후 같은 세션 쿠키로 `GET /app/me` → 401(L186, L1140).
7. GitHub에 primary·verified 이메일이 없는 계정 → 로그인 거부 및 안내, `users`·`workspaces` 행 생성 없음(L186).
8. `beta_allowlist`에 없는 GitHub user ID → 로그인 거부(L186).
9. 같은 사용자가 동시에 callback 2건 완료 → `workspaces` 행 1개(UNIQUE(owner_user_id), L391, L1157).
10. 이메일만 같고 GitHub user ID가 다른 두 계정 → 서로 다른 `users` 행(병합 없음). 같은 GitHub user ID의 이메일 변경 → 같은 `users` 행으로 로그인(L186, L379~L380).
11. DB에는 세션 비밀 원문이 없고 `secret_hash`(SHA-256)만 있다. 쿠키는 HttpOnly/Secure/SameSite=Lax(L186).
12. 마지막 사용 후 12h 경과 또는 생성 후 7d 경과 세션 → 401(L186).

### T03 — 포털 링크·회전(PRD L1463)
1. 서버·클라이언트 로그, `Referer` 헤더, 캐시 응답, 카톡 미리보기에 token secret이 없다: 포털 페이지 GET은 공용 OG 문구만 반환하고, 비밀은 fragment→POST body로만 전달, 응답 헤더 `Cache-Control: no-store`·`Referrer-Policy: no-referrer`·`X-Robots-Tag: noindex, nofollow`(L188, L192).
2. 같은 프로젝트에 `rotate` 2건 동시 요청 → 완료 후 `revoked_at IS NULL`인 token 정확히 1개(L480, L1109).
3. 회전 commit 후 이전 token으로 exchange → 거부. 이전 token에 묶인 portal session으로 mutation → 거부, 해당 session·OTP challenge의 `revoked_at` 설정됨(L191, L1109).
4. `revoke`(204) 후 해당 프로젝트 portal session으로 조회 → 거부(L1183).
5. 발급 후 90일 경과 token으로 exchange → 거부(만료 확인 시 410 LINK_EXPIRED, L192, L1144). portal session idle 24h/absolute 7d 경과 → 401(L192, L1140).
6. 비밀 불일치 exchange → 토큰 존재 여부를 드러내지 않는 동일 일반 오류(L1144).
7. 회전 후에도 기존 `signoffs`·요청 receipt 행은 유지(L191). receipt는 새 portal session에서 재교환 가능(L193).
8. `copy` 응답은 no-store이고 감사 로그가 남는다. KMS 장애 시 복사·회전 실패 안내(L190).

### 관련 TC(다른 문서 소유)
- T10 receipt 분실·다른 브라우저 → `docs/40_request_scope.md` §5. T13 OTP 다른 이메일·만료·5회·재사용·다른 session → `docs/50_review_signoff.md` §5. T18 OTP 폭주·Redis 장애 → `docs/90_security_privacy_ops.md` §5. T19 카톡 인앱 링크 → `docs/80_ui_common.md` §4.

## §6 미결·PRD 불명확

1. PRD L1363~L1376 vs L1346: §9.1 표에 로그인·랜딩 화면 경로가 없다(흐름도 노드만). 로그인 화면 경로·랜딩 유무 결정 필요. (OI-054)
2. PRD L186 vs L1157: 검증 이메일 없음·beta 미허용 시 "로그인 거부 및 안내"의 HTTP 상태·오류 코드·리다이렉트 대상이 정해지지 않음(callback 성공은 303). (OI-033)
3. PRD L1156: GET `/auth/github/login`의 입력(복귀 경로 등)과 state의 "세션/시도 바인딩"(L186)을 위한 브라우저 바인딩 수단(쿠키 등, `browser_binding_hash` L410)이 미정. (OI-055)
4. PRD L186·L192 vs L397~L406·L481~L493: "CSRF 토큰(세션 바인딩)"을 저장할 컬럼이 없다. 생성·검증 방식 미정. (OI-056)
5. PRD L192 "별도 개발자 쿠키 이름": 개발자·포털 쿠키 이름 미정. (OI-057)
6. PRD L186(12h idle/7d absolute)·L192(idle 24h/absolute 7d) vs L403·L488: `expires_at`이 absolute 만료인지, idle 판정이 `last_seen_at` 기준인지, `last_seen_at` 갱신 주기가 명시되지 않음. (OI-058)
7. PRD L1159: GET `/app/me`의 "beta 한도" 의미와 응답 필드명이 정의되지 않음. (OI-059)
8. PRD L212·L1129 vs L389~L396·L1160: PATCH `W`는 mutation이지만 `workspaces`에 `row_version`이 없고 L1160에 `expected_version` 입력도 없다. 동시성 제어 방식 결정 필요. (OI-040)
9. PRD L192 "token 자체 만료 90일(Owner 재발급 필요)" vs L480·L1182~L1183: `uq_portal_current`는 `revoked_at IS NULL`만 보므로 만료됐지만 폐기되지 않은 token이 현재 token으로 남는다. 재발급이 `rotate`인지, `revoke` 후 새 token 발급 경로가 있는지 미정. (OI-060)
10. PRD L472 `token_prefix`(≤12자): prefix에 비밀 몇 글자를 넣는지 미정(노출 범위가 보안에 영향). (OI-061)
11. PRD L190: KMS unavailable 시 copy·rotate의 HTTP·오류 코드 미정(§7.1 표의 503 PROVIDER_UNAVAILABLE 적용 여부 불명확, L1148). (OI-033)
12. PRD L1144 "익명 비밀 불일치는 동일 일반 오류": 구체 HTTP·코드 미정. exchange에 대한 rate limit도 §8.3(L1330은 Public GET만)에 없다. (OI-029, OI-009)
13. PRD L200·L1247: PAUSED·COMPLETED·ARCHIVED 프로젝트에서 copy/rotate/revoke 허용 여부 미정. 보존 종료 시 차단(L192)의 구현 주체·시점 미정. (OI-015)
14. PRD L186 "GitHub App의 primary·verified 이메일": 사용자 이메일 조회 주체(사용자 토큰 + 계정 권한 `Email addresses: read`, L220)로 해석하는지 문구가 모호. (OI-062)
15. PRD L381 `users.name nonempty_text NOT NULL`: GitHub 프로필 이름이 비어 있을 때의 값 출처 미정. 재로그인 시 `email`·`name` 갱신 여부도 미정(`users`에 `updated_at` 없음). (OI-063)
16. PRD L382 `users.disabled_at`: 비활성 사용자 로그인 거부·세션 철회 규칙이 본문에 없음(L1433 "계정 비활성화와 물리 삭제를 구분"만 있음). (OI-064)
17. PRD L186 "보관 필요 시 KMS 암호화": user access token 보관 컬럼이 DDL(L377~L419)에 없다. 보관하지 않는 것으로 볼지 결정 필요. (OI-065)
18. PRD L1281: `beta_allowlist`에서 제거된 사용자의 기존 dev session 처리 규칙 없음. (OI-066)
19. PRD L194 vs L1336: OTP "시간당 3회/프로젝트·이메일·IP"가 축별 각각 3회인지 합산 3회인지 모호(L1336 "합산"). (OI-010)
20. PRD L188: 포털 페이지 GET이 제공하는 "공용 OG 문구"의 내용 미정. (OI-067)
21. 정합성 확인(문제 없음 기록): D01(L19) → L188·L193·L194 반영, D03(L21) → L190~L191·TX02(L1109) 반영 확인. §13 AUTH-01(L1526)·AUTH-02(L1527)·AUTH-03(L1528)·AUTH-04(L1546)·AUTH-05(L1529)·AUTH-07(L1548)·AUTH-08(L1549)·AUTH-09(L1550)의 반영 위치가 본문 §4.1~§4.2·§6.3·§7.2·§7.6에 실제로 존재함을 확인. AUTH-06(L1547)은 `docs/00_common.md` §7·`docs/90_security_privacy_ops.md` 소유. (OI 해당 없음: 미결 아님, `docs/99_open_issues.md` 제외 항목)
