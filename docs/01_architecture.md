# QuietBridge 제품 개요·아키텍처

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §1(L30~L51), §2.1(L55~L64), §2.3(L79~L83), §3.1(L102~L126), §3.2(L128~L156), §12(L1485~L1518)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

---

## §1 제품 개요

### 1.1 한 줄 정의
한국의 외주 개발자·소규모 개발 에이전시를 위한 **GitHub 연동 비동기 진척 포털 & AI 스코프 방어 SaaS**. 고객이 진행 상황을 스스로 확인하고 요청을 남기며, 개발자는 집중 시간을 보호하고 승인된 계약 범위와 검수 기록을 관리한다 (PRD §1.1 L34).

### 1.2 문제와 해결 메커니즘
| 문제 | 해결 메커니즘 | 기대 결과(가설) | 근거 |
|---|---|---|---|
| 카톡 재촉과 즉답 기대 | 집중 상태·확인 예정 시간, 공개 브리핑 | 비동기 소통 유도 | (PRD §1.2 L40) |
| 기술 내용이 비개발자에게 불투명 | 승인 후 공개하는 쉬운 한국어 진척 요약 | 이중 기록 부담 및 불안 완화 | (PRD §1.2 L41) |
| 감정적·복합 요청과 스코프 크립 | 원문 보존, 항목별 구조화, 계약 기준선 비교, 개발자 회신 | 합의 근거와 협의 비용 개선 | (PRD §1.2 L42) |
| 구두 승인과 검수 분쟁 | 고정 검수 버전·지정 이메일 확인·증빙 PDF | 승인 당시 기록의 재현성 향상 | (PRD §1.2 L43) |

**비목표**: 범용 프로젝트 관리, 업무 일정 자동 보장, 계약 해석·공수·견적의 AI 자동 확정, 전자계약/공인 인증 대행, GitHub 코드 호스팅, 클라이언트 CRM. 근거가 제시되지 않은 시장 수치는 제품 가설로만 취급한다 (PRD §1.2 L45).

### 1.3 사용자와 성공 시나리오
| 사용자 | 시나리오 | 근거 |
|---|---|---|
| 개발자(Owner) | GitHub 로그인 → 저장소 연결 → 공개 범위와 계약 기준선 확정 → 포털 공유 → 집중 모드·브리핑 운영 → 요청 판정/회신 → 검수 요청·증빙 조회 | (PRD §1.3 L49) |
| 고객(Visitor/Requester) | 카톡 링크 → 진척 및 확인 예정 시간 확인 → 요청 접수 → 자신의 조회 링크 보관 → 공식 회신 확인. 회원가입·앱 설치 없음 | (PRD §1.3 L50) |
| 고객 승인자(Approver) | 공개 검수 버전 확인 → 등록된 이메일로 받은 일회용 인증 코드 입력 → 체크리스트·동의·서명 → 승인 접수 → PDF 준비 후 다운로드. 이메일 인증은 사서함 접근 확인이지 법적 대표권을 증명하지 않는다 | (PRD §1.3 L51) |

권한 매트릭스(Owner/Visitor/Requester/Approver/Worker) → `docs/10_auth_tenant.md` (PRD §4.1 L168~L182).

### 1.4 필수 운영 루프 (MVP/v1)
| ID | 포함 기능 | 완료 기준 | 상세 문서 | 근거 |
|---|---|---|---|---|
| M0 | GitHub 로그인, 사용자당 워크스페이스 1개(단일 소유자), 저장소 연결/동기화, 계약 기준선 확정, 보안 포털 | 권한 검증·회전·동기화 복구·초기 온보딩 성공 | 10, 20 | (PRD §2.1 L59) |
| M1 | 프로젝트 집중 배너, 정기 확인 슬롯, 미확인 요청 수 | 고객 접수는 항상 가능(활성 프로젝트 기준), 종료/연장/지난 시간 표시 일관 | 30 | (PRD §2.1 L60) |
| M2 | GitHub Issues/Milestones 진척, PR 참고, 정기/수동 브리핑 초안, 편집·승인 발행, 카톡 복사 | 초안 유출 없음, 중복·누락 방지, 공개율 정의 고정 | 20, 30 | (PRD §2.1 L61) |
| M3 | 무로그인 접수(텍스트, 선택 이미지 첨부), 최대 1회 질문 라운드, 감정 순화, 항목별 스코프 판정·회신·Issue 생성 | AI 장애에도 원문 전달, 항목 단위 독립 처리, 조회권 분리 | 40, 70 | (PRD §2.1 L62) |
| M4 | 고정 검수 버전, 반려·재검수, 이메일 OTP, 간편 서명, 불변 승인 기록·PDF | 중복 승인 방지, PDF 장애 후 복구, 양측 권한 조회 | 50 | (PRD §2.1 L63) |
| M5 | 운영 필수: 서버 한도, 감사, 개인정보 정책, 백업/복구, 수동 fallback, 테스트 | §10~11 출시 조건 충족 | 00 §7, 90, 95 | (PRD §2.1 L64) |

"상세 문서" 열은 `_CONTRACT` 소유 배정에 따른 참조이다. 제품 제약(§2.2) → `docs/00_common.md` §2. KPI(§2.4) → `docs/95_test_release.md` §1.

---

## §2 릴리스 경계·모듈 경계

### 2.1 릴리스 구분
- 제품 릴리스: MVP(v1) → 결제(v2) → 기능 확장(v3). 문서 리비전 2.0과 제품 v2는 별개이다 (PRD 머리말 L4).
- **v2 — 결제/구독**: Toss 자동결제 계약, 빌링키, 결제/청구 대사, 요금제 및 권한 한도, 카드 교체, 갱신·해지·환불·실패 정책. v1 사용량 원장을 기반으로 설계하되 실제 가격은 파일럿 원가 검증 후 확정. 다른 기능 확장 금지 (PRD §2.3 L81).
- **v3 — 기능 확장**: 복수 repo, GitHub Projects v2, 워크스페이스 다인 역할/초대 및 Studio 좌석/추가 좌석 과금, 워크스페이스 전체 집중, 이메일/푸시 Digest, 알림톡, 스크린샷 AI 분석, 견적·change order·계약서 PDF 추출, 포트폴리오 변환, Linear/Notion 연동, 수동 진척 전용 프로젝트, 다중 승인/강화 전자서명. 각각 수요/보안/원가/마이그레이션 검증 후 도입 (PRD §2.3 L82).

### 2.2 MVP 금지 규칙
- MVP에는 후속 기능의 가짜 버튼, 선구현 테이블, 비활성 결제 코드, 노출되지 않는 결제 API, 미래 기능 전용 의존성을 두지 않는다 (PRD §2.3 L83).
- 확장성을 위해 workspace/project 안정 ID와 모듈 경계만 유지한다 (PRD §2.3 L83).
- 결제/webhook/toss 경로 없음 (PRD §7.7 L1281).
- 위 범위 이외 신규 기능이나 v2/v3 코드 스캐폴딩은 MVP에 포함하지 않는다 (PRD §14 L1620).

### 2.3 "구현하지 않음" 목록 — v2 (PRD §12.1)
- 기존 후보 요금(Free 0원/Pro 월 29,000원/Studio 월 79,000원 VAT 포함)은 사업 가설로 보존. v2는 Free/Pro 단일 Owner 중심 요금제 검증부터, Studio/좌석은 v3. '무제한 AI' 확정 금지. v1 `workspace_id`와 usage 원장을 유지하며 결제 모듈/entitlement만 추가 (PRD §12.1 L1489).
- v2 필수 설계·출시 조건 BILL-01~BILL-08 (PRD §12.1 L1491~L1500). 추적 → `docs/95_test_release.md` §5.

| 검수 대응 | v2 필수 설계·출시 조건(요지) | 근거 |
|---|---|---|
| BILL-01 | 사업자·Toss 자동결제 계약/심사, SDK v2 빌링 인증 테스트, 상용 MID/키 확보 후 결제 활성화 | (PRD L1493) |
| BILL-02 | GitHub와 Toss webhook 처리 규격 분리, 이벤트별 실제 서명/검증 수단 확인, 서버 결제 조회/주문 대조, durable inbox 이후 HTTP 200 ACK | (PRD L1494) |
| BILL-03 | 자동결제 성공 웹훅 비전제, 승인 API 응답과 payment 조회 대사, 타임아웃 UNKNOWN, 취소/변경 이벤트 별도 | (PRD L1495) |
| BILL-04 | subscription+period 고유 invoice, payment attempt 및 안정적인 orderId/idempotency key, 응답 불명 대사 전 자동 재청구 금지 | (PRD L1496) |
| BILL-05 | billing cycle KST/말일 규칙, 업/다운그레이드 다음 주기, 실패 유예/재시도/해지·환불·취소·영수증 정책, 상태 머신 | (PRD L1497) |
| BILL-06 | entitlement/usage ledger, 원자적 한도 할당, 초과 프로젝트 읽기 전용/증빙 접근 보존, 데이터 삭제로 벌칙 금지 | (PRD L1498) |
| BILL-07 | 실제 사용량 기반 원가/마진 민감도 및 상한, 비용 경보/초과 정책, 사용자 고지 | (PRD L1499) |
| BILL-08 | customerKey와 billing key 수명 분리, 기본 카드 unique, KMS envelope/nonce/key version, 카드 교체·폐기, 원문 키 로그/프론트 노출 금지 | (PRD L1500) |

- v2 후보 엔티티 `billing_customers`, `billing_keys`, `subscriptions`, `invoices`, `payment_attempts`, `payment_webhook_inbox`, `entitlements`는 **v1 DDL에 생성하지 않는다**. 요금제/결제 UI·API는 v2 PRD/DDL/OpenAPI 별도 검수 후 구현. Gate Paid 검증 전 유료 기능 비활성 (PRD §12.1 L1502).

### 2.4 "구현하지 않음" 목록 — v3 (PRD §12.2)
| 기능 | 확장 방향 및 선행 검증 | 근거 |
|---|---|---|
| 복수 Repository | project_repositories 및 repo ID 포함 외부 키/마일스톤 매핑; 단일 repo row 안전 이관, 번호 충돌·권한 검증 | (PRD L1508) |
| GitHub Projects v2 | organization 권한·GraphQL·웹훅/보드 필드 매핑 PoC 후 구현 | (PRD L1509) |
| 워크스페이스 다인/Studio | workspace_members와 역할/초대/해임/소유권, Owner 결제 권한, 좌석 원장 및 추가 12,000원 후보 가격 검증; v2 결제 상태와 연동 | (PRD L1510) |
| 워크스페이스 전체 집중 모드 | workspace/project 우선순위·동시 세션 및 예외 규칙 | (PRD L1511) |
| 이메일·푸시 Digest / 알림톡 | 알림 채널/수신 동의·템플릿 심사·스케줄·중복 발송 방지, 비용 검증 | (PRD L1512) |
| 스크린샷 AI 분석 | 명시 opt-in, 이미지 개인정보·NDA·보존·비용·품질 검사 | (PRD L1513) |
| 수동 진척 프로젝트 | GitHub 없이 계약 기준선/진척 정의 및 고객 검증 별도 설계 | (PRD L1514) |
| 추가견적/Change order/계약 PDF | 합의 버전·변경 요청·견적 승인, 계약서 추출 검증과 보안, AI 최종 확정 금지 | (PRD L1515) |
| 포트폴리오 변환 | 종료 프로젝트 공개 동의·NDA·익명화·별도 발행 | (PRD L1516) |
| Linear/Notion | 각각 권한·양방향 충돌·외부 ID·동기화/삭제 모델 | (PRD L1517) |
| 다중 승인/강화 전자서명 | 승인자 대표권, quorum, 독립 타임스탬프/서명 검증, 법률 검토 및 마이그레이션 | (PRD L1518) |

### 2.5 모듈 경계
- 단일 서비스 모노레포(마이크로서비스 불필요). API와 작업 워커는 프로세스 분리, PDF는 별도 네트워크 차단 렌더 프로세스 (PRD §3.1 L104).
- workspace는 결제/협업 확장의 루트, project는 고객 데이터 격리 루트 (PRD §6.1 L369) → 데이터 책임 상세 `docs/02_db_core.md` §1.
- 도메인 모듈과 소유 문서 대응(문서 배정은 T0-04 작성 계약 기준이며 PRD 규칙이 아니다. 루프 ID 근거: PRD §2.1 L59~L64):

| 모듈(PRD 루프) | 소유 문서 |
|---|---|
| 인증·테넌트·포털 세션(M0) | `docs/10_auth_tenant.md` |
| GitHub 연동·프로젝트·기준선(M0, M2 진척) | `docs/20_github_project_baseline.md` |
| 집중·브리핑(M1, M2) | `docs/30_focus_briefing.md` |
| 요청·스코프(M3) | `docs/40_request_scope.md` |
| 검수·증빙(M4) | `docs/50_review_signoff.md` |
| 파일·작업·웹훅(공통 인프라) | `docs/60_files_jobs_webhook.md` |
| AI 파이프라인 | `docs/70_ai_pipeline.md` |
| 보안·개인정보·운영(M5) | `docs/90_security_privacy_ops.md` |

---

## §3 스택·구성도

### 3.1 스택
| 계층 | 기술 | 근거 |
|---|---|---|
| 언어/런타임 | Python 3.12 | (PRD §3.1 L104) |
| API | FastAPI, Pydantic v2 | (PRD §3.1 L104) |
| ORM/마이그레이션 | SQLAlchemy Async 2.x, Alembic | (PRD §3.1 L104) |
| DB | PostgreSQL 16 | (PRD §3.1 L104) |
| 캐시/큐 | Redis, ARQ | (PRD §3.1 L104) |
| 프런트엔드 | React/Vite/TypeScript SPA | (PRD §3.1 L104) |
| 저장소 | S3 호환 private storage | (PRD §3.1 L104) |
| PDF | WeasyPrint | (PRD §3.1 L104) |
| 메일 | 트랜잭션 이메일 공급자 | (PRD §3.1 L104) |
| AI | 승인된 LLM | (PRD §3.1 L104) |

- 버전은 lockfile에 고정하고 배포 전 CVE·호환성 점검 (PRD §3.1 L104).
- 단일 리전/관리형 DB 권장 (PRD §3.1 L104).

### 3.2 구성도 (PRD §3.1 L106~L124 원문)
```mermaid
flowchart TB
  D[개발자 SPA] -->|HTTPS / 세션 쿠키| A[FastAPI]
  C[고객 SPA] -->|HTTPS / 프로젝트 세션| A
  G[GitHub App] -->|서명 웹훅| H[Webhook Receiver]
  H -->|검증 후 영속 inbox + job| P[(PostgreSQL)]
  A --> P
  A -->|인가된 파일 처리| S[(Private Object Storage)]
  A --> R[(Redis: 제한 및 실행 큐)]
  P -->|DB inbox/outbox + lease| W[ARQ Worker / Scheduler]
  W --> R
  W --> P
  W -->|허용된 API/필드| G
  W -->|최소 텍스트| L[승인된 LLM API]
  W -->|OTP 발송| E[Transactional Email]
  W -->|고정 템플릿| F[격리 PDF 렌더러]
  F --> S
  W --> S
```

### 3.3 구성 원칙
- DB가 업무 상태 및 작업 원장 진실의 원천; Redis는 유실될 수 있는 실행 가속 계층 (PRD §3.1 L126) → 공통 규약 `docs/00_common.md` §3.
- SPA는 API와 동일 origin 배포, HTTPS/HSTS, CORS 기본 불허, CSRF 검증 (PRD §3.1 L126) → `docs/00_common.md` §5.
- 수평 확장 시 DB 락·고유 키·lease 사용, 메모리 전용 락 금지 (PRD §3.1 L126).
- Redis 용도: 제한(rate limit) 및 실행 큐 (PRD §3.1 L114).

---

## §4 디렉터리·책임

### 4.1 저장소 구조 (PRD §3.2 L130~L149 원문)
```text
# 저장소 루트
backend/app/
  core/          # config, crypto, db, auth, scope, errors, clock
  models/        # §6 SQLAlchemy 매핑
  schemas/       # app/portal/webhook DTO; Pydantic strict
  api/v1/        # auth, workspaces, projects, github, baseline, focus,
                 # briefings, requests, reviews, files, webhooks
  services/      # 각 도메인 트랜잭션 및 정책 (외부 I/O 분리)
  integrations/  # github, llm, mail, storage, kms (허용 필드/타임아웃)
  workers/       # inbox/outbox, sync, briefing, triage, otp, pdf, retention
  templates/pdf/ # 고정 템플릿, 승인된 한글 폰트
backend/alembic/
backend/tests/{unit,integration,contract,e2e,security}/
frontend/src/{routes,features,components,lib,styles}/
infra/           # 배포, DB/Redis/스토리지, 백업, 모니터링
tools/           # 개발 도구
docs/            # 계약 문서
docker-compose.yml # 로컬 DB, Redis, 테스트용 스토리지/메일
```

### 4.2 책임
| 경로 | 책임 | 근거 |
|---|---|---|
| `backend/app/core/` | config, crypto, db, auth, scope, errors, clock | (PRD §3.2 L133) |
| `backend/app/models/` | §6 SQLAlchemy 매핑 | (PRD §3.2 L134) |
| `backend/app/schemas/` | app/portal/webhook DTO; Pydantic strict | (PRD §3.2 L135) |
| `backend/app/api/v1/` | auth, workspaces, projects, github, baseline, focus, briefings, requests, reviews, files, webhooks | (PRD §3.2 L136~L137) |
| `backend/app/services/` | 각 도메인 트랜잭션 및 정책(외부 I/O 분리) | (PRD §3.2 L138) |
| `backend/app/integrations/` | github, llm, mail, storage, kms(허용 필드/타임아웃) | (PRD §3.2 L139) |
| `backend/app/workers/` | inbox/outbox, sync, briefing, triage, otp, pdf, retention | (PRD §3.2 L140) |
| `backend/app/templates/pdf/` | 고정 템플릿, 승인된 한글 폰트 | (PRD §3.2 L141) |
| `backend/alembic/` | 마이그레이션 → 전략 `docs/02_db_core.md` §8 | (PRD §3.2 L142) |
| `backend/tests/` | → `docs/95_test_release.md` §6 | (PRD §3.2 L143) |
| `frontend/src/` | routes, features, components, lib, styles | (PRD §3.2 L144) |
| `infra/` | 배포, DB/Redis/스토리지, 백업, 모니터링 | (PRD §3.2 L145) |
| `tools/` | 개발 도구 | (PRD §3.2 L146) |
| `docs/` | 계약 문서 | (PRD §3.2 L147) |
| `docker-compose.yml` | 로컬 DB, Redis, 테스트용 스토리지/메일 | (PRD §3.2 L148) |

- SQLAlchemy 모든 변경 경로는 동일 서비스 사용 (PRD §6.3 L1104).

---

## §5 개발 환경·외부 대체물

| 항목 | 내용 | 근거 |
|---|---|---|
| 로컬 DB/Redis | PG16·Redis는 Docker Desktop + compose 사용. 설치는 별도 승인 후 진행하며 Windows 가상화·WSL2 사용 가능 여부는 미확인 | (PRD §3.2 L153) |
| PDF 렌더러 | 개발·운영 모두 컨테이너에서 별도 프로세스로 실행 | (PRD §3.2 L153) |
| 패키지 도구 | 백엔드 uv(Python 3.12), 프런트 npm | (PRD §3.2 L154) |
| 포트·DB | 개발 포트 8000·5173, DB `quietbridge_dev`, 테스트 DB `quietbridge_test` (`work/PROJECT.md` 기입값) | (PRD §3.2 L154) |
| KMS 대체물 | 로컬 키 파일 기반 envelope (어댑터 뒤) | (PRD §3.2 L155) |
| S3 대체물 | MinIO (compose, 어댑터 뒤) | (PRD §3.2 L155) |
| 메일 대체물 | Mailpit (compose, 어댑터 뒤) | (PRD §3.2 L155) |
| GitHub App | 개발용 GitHub App은 사용자가 직접 등록. 웹훅 중계 도구는 S2 직전 재확인 | (PRD §3.2 L155) |
| LLM | 개발 중 LLM mock + 수동 모드 | (PRD §8.1 L1311) |
| 브랜치·커밋 | 첫 커밋은 `main` 브랜치, 이후 작업 단위 브랜치. 커밋은 사용자 요청 시에만 수행 | (PRD §3.2 L156) |

- 프로젝트 값(포트·DB·명령)의 단일 원천은 `work/PROJECT.md`이다(PRD L154가 이를 기입값으로 지칭).
- staging/prod 환경 분리·CI 구성 → `docs/90_security_privacy_ops.md` (PRD §10.3 L1437).

---

## §6 미결·PRD 불명확

1. PRD L28 vs L57~L64 (및 L1591): D10·MVP-02의 "핵심 4루프"/"4개 운영 루프"가 §2.1의 M0~M5(6개 행) 중 어느 4개인지 정의되지 않았다(M5는 운영 필수, M0는 기반으로 보이나 PRD 문언에 없음).
2. PRD L104/L1613: 트랜잭션 이메일 공급자 미선정. PRD L1311/L1615: LLM 공급자·모델·리전 미정(PoC 시점 결정).
3. PRD L153: Docker Desktop 설치는 별도 승인 필요, Windows 가상화·WSL2 가용성 미확인.
4. PRD L155: 개발용 웹훅 중계 도구 미정(S2 직전 재확인).
5. PRD L106~L124 vs L186·L221: 구성도에는 GitHub 호출이 Worker(W→G)만 있으나, OAuth callback·설치 callback에서 API가 GitHub `/user/installations` 등을 직접 조회해야 한다(L221). API→GitHub, API→KMS 경로가 구성도에 없다(KMS는 L139·L190에 등장).
6. PRD L136~L137 vs §7: `api/v1/` 모듈 목록에 portal(공개 포털), milestones/signoffs, audit, jobs, health, me 관련 모듈이 명시되지 않았다. 배치 모듈 미정.
7. PRD L140 vs L1321·L1425·L1433: `workers/` 목록에 INTAKE 질문 파이프라인 작업과 `qb_cleanup` 첨부 정리 worker가 별도로 명시되지 않았다(`triage`·`retention`에 포함되는지 불명확).
8. PRD L156 "첫 커밋은 `main` 브랜치": 저장소 운영 지시이며 설계 계약은 아님. 현재 상태 확인은 범위 밖(미확인).
9. PRD 외부 문서 참조(미확인): `PRD_REVIEW_V2.md` Q01~Q03, Q05, Q07, Q18~Q19(L151), `work/PROJECT.md`(L154). 열람하지 않았다.
10. PRD L83 "모듈 경계만 유지": 모듈 간 의존 방향·공개 인터페이스 규칙이 없다(미정, PRD 근거 없음).
