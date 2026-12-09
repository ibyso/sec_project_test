# QuietBridge — MVP PRD 및 시스템 아키텍처

> 문서 리비전: 2.0 (PRD_REVIEW_V2 권장안 반영본) | 기준일: 2026-12-09  
> 제품 릴리스: MVP(v1) → 결제(v2) → 기능 확장(v3). 문서 리비전 2.0과 제품 v2는 별개이다.  
> 입력: `saas_prd_and_architecture.md`(1차 기안), `QuietBridge_1차_설계_검수.xlsx`(71건 및 결정사항 10건), 이번 개정 요청, `PRD_REVIEW_V2.md`(권장안).  
> 범위: PRD, 권한·상태 전이, 아키텍처, PostgreSQL 16 DDL 기준안, FastAPI API 계약, UX, AI·보안·운영·테스트·출시 게이트.  
> 상태: 구현 기준 개정안. 정적 설계 검토 기준이며, 실제 PostgreSQL 마이그레이션·외부 API·부하·보안 침투 테스트 및 법률 검토는 아직 수행하지 않았다.

## 0. 문서 규칙과 개정 결정

- 이번 갱신본은 `PRD_REVIEW_V2.md` C절 권장안 및 B절 구현메모를 반영한다. 원본 PRD는 보존한다. 확정 결정은 `work/DECISIONS.md`, 정정 계약은 `docs/`(00_common → DB → API → 화면)에 기록하며 이후 `docs/` 계약을 우선한다.

- **MUST(필수)**: MVP 출시 게이트에 포함. **SHOULD(권장)**: 구현 방안을 제시하되 필수 조건을 약화하지 않는 대안 가능. **LATER(후속)**: MVP 코드·UI·API·DB에 선구현하지 않는다.
- §2의 제품 범위, §4의 권한 및 상태 전이, §6의 DB, §7의 API를 함께 변경한다. API 권한은 서버에서 강제하며 화면 숨김을 접근 통제 수단으로 사용하지 않는다. DDL에 표현할 수 없는 도메인 제약은 §6.3의 트랜잭션 명세가 필수다.
- 사용자가 확정한 사항: Toss 결제는 v2, 모든 후순위 항목은 v3, MVP 엄격 제한. 아래 숫자·기간·정책은 검수 권고를 구체화하기 위해 채택한 **초기 설계값**이며, PoC/계약/파일럿으로 조정 가능하다. 보안·격리·증빙 규칙을 낮추는 변경은 재검수한다.

| 결정 ID | 개정 결정 | 적용 위치 |
|---|---|---|
| D01 | 공용 열람 링크, 무로그인 접수, 요청별 비밀 조회권, 지정 승인 이메일 OTP | §4, §5.3~5.4, §7 |
| D02 | GitHub.com, 프로젝트당 저장소 1개, Issues/Milestones 중심, PR 보조 | §5.1 |
| D03 | 링크 검증은 해시, 원문 재복사용 별도 KMS 암호문, 즉시 회전/세션 폐기 | §4.2 |
| D04 | 확정 계약 기준선 버전, 항목별 최종 판정, 수정 사용 원장 | §5.1, §5.3 |
| D05 | 공개된 최초 계약 이슈 기반 완료율; 미산정·오래된 동기화 표시 | §5.2 |
| D06 | 요청 시 검수 버전 동결, 지정 이메일 인증, 승인 증빙 불변, PDF 비동기 | §5.4 |
| D07 | 텍스트 전용 AI, 공급자 승인 게이트, 한도·fallback·사람 검토 | §8 |
| D08 | MVP 무료 베타만; 모든 Toss/구독 과금은 v2 게이트 | §2, §12 |
| D09 | 프로젝트 단위 집중 모드, 응답 슬롯·미확인 인박스, 이메일/푸시 Digest 없음 | §5.2 |
| D10 | 단일 소유자·활성 프로젝트 1개, 핵심 4루프, 6주 목표(보장 아님) | §2, §11 |

## 1. 제품 기획

### 1.1 한 줄 정의

한국의 외주 개발자·소규모 개발 에이전시를 위한 **GitHub 연동 비동기 진척 포털 & AI 스코프 방어 SaaS**. 고객이 진행 상황을 스스로 확인하고 요청을 남기며, 개발자는 집중 시간을 보호하고 승인된 계약 범위와 검수 기록을 관리한다.

### 1.2 문제 및 가치

| 문제 | 해결 메커니즘 | 기대 결과(가설) |
|---|---|---|
| 카톡 재촉과 즉답 기대 | 집중 상태·확인 예정 시간, 공개 브리핑 | 비동기 소통 유도 |
| 기술 내용이 비개발자에게 불투명 | 승인 후 공개하는 쉬운 한국어 진척 요약 | 이중 기록 부담 및 불안 완화 |
| 감정적·복합 요청과 스코프 크립 | 원문 보존, 항목별 구조화, 계약 기준선 비교, 개발자 회신 | 합의 근거와 협의 비용 개선 |
| 구두 승인과 검수 분쟁 | 고정 검수 버전·지정 이메일 확인·증빙 PDF | 승인 당시 기록의 재현성 향상 |

비목표: 범용 프로젝트 관리, 업무 일정 자동 보장, 계약 해석·공수·견적의 AI 자동 확정, 전자계약/공인 인증 대행, GitHub 코드 호스팅, 클라이언트 CRM. 시장 점유율 등 원문에서 근거가 제시되지 않은 수치는 제품 가설로만 취급한다.

### 1.3 사용자와 성공 시나리오

- 개발자(Owner): GitHub 로그인 → 저장소 연결 → 공개 범위와 계약 기준선 확정 → 포털 공유 → 집중 모드·브리핑 운영 → 요청 판정/회신 → 검수 요청·증빙 조회.
- 고객(Visitor/Requester): 카톡 링크 → 진척 및 확인 예정 시간 확인 → 요청 접수 → 자신의 조회 링크 보관 → 공식 회신 확인. 회원가입·앱 설치 없음.
- 고객 승인자(Approver): 공개 검수 버전 확인 → 등록된 이메일로 받은 일회용 인증 코드 입력 → 체크리스트·동의·서명 → 승인 접수 → PDF 준비 후 다운로드. 이메일 인증은 사서함 접근 확인이지 법적 대표권을 증명하지 않는다.

## 2. MVP 범위 및 버전 경계

### 2.1 필수 운영 루프 (MVP/v1)

| ID | 포함 기능 | 완료 기준 |
|---|---|---|
| M0 | GitHub 로그인, 사용자당 워크스페이스 1개(단일 소유자), 저장소 연결/동기화, 계약 기준선 확정, 보안 포털 | 권한 검증·회전·동기화 복구·초기 온보딩 성공 |
| M1 | 프로젝트 집중 배너, 정기 확인 슬롯, 미확인 요청 수 | 고객 접수는 항상 가능(활성 프로젝트 기준), 종료/연장/지난 시간 표시 일관 |
| M2 | GitHub Issues/Milestones 진척, PR 참고, 정기/수동 브리핑 초안, 편집·승인 발행, 카톡 복사 | 초안 유출 없음, 중복·누락 방지, 공개율 정의 고정 |
| M3 | 무로그인 접수(텍스트, 선택 이미지 첨부), 최대 1회 질문 라운드, 감정 순화, 항목별 스코프 판정·회신·Issue 생성 | AI 장애에도 원문 전달, 항목 단위 독립 처리, 조회권 분리 |
| M4 | 고정 검수 버전, 반려·재검수, 이메일 OTP, 간편 서명, 불변 승인 기록·PDF | 중복 승인 방지, PDF 장애 후 복구, 양측 권한 조회 |
| M5 | 운영 필수: 서버 한도, 감사, 개인정보 정책, 백업/복구, 수동 fallback, 테스트 | §10~11 출시 조건 충족 |

### 2.2 엄격한 제품 제약

| 항목 | MVP 정책 |
|---|---|
| 사용 대상 | 초대/승인된 파일럿 개발자(`beta_allowlist`); 사용자당 워크스페이스 1개, 1인 운영 모델(Owner 1명) |
| 프로젝트 | 워크스페이스당 ACTIVE+PAUSED 합계 최대 1개. 종료된 프로젝트는 보존기간 동안 읽기 전용. 폐기된 DRAFT(DISCARDED)는 읽기 불가·목록 제외. 새 활성 프로젝트 생성은 이전 프로젝트 종료/보관 후 가능 |
| GitHub | GitHub.com만; 활성 프로젝트당 단일 repository, 프로젝트 간 동일 repo 중복 활성 연결 금지. 수동 진척 전용 프로젝트 미지원. GitHub 권한/연결 불가 시 안내 및 기존 정보 읽기 |
| AI | 서버 한도 내에서만 동작, 승인된 공급자 1개 어댑터 우선. 이미지 내용 AI 분석 없음, 모델 자동 전환 없음 |
| 알림 | 개발자 인앱 미확인 수, 고객에게는 카톡 수동 공유. 이메일은 승인 OTP 등 보안·서비스 필수 메일만. 자동 카톡/푸시/브리핑 메일 없음 |
| 검수 | 버전당 승인자 1명, 지정 이메일 확인, 서명 또는 접근성 대체 동의, 추가 변경은 신규 검수 버전으로 |
| 비용 | 무료 베타, 카드 정보/빌링키/유료 구독/결제 UI/결제 웹훅 없음. 사용량 제한은 과금과 무관한 운영 안전장치 |
| 언어/시간 | 한국어, Asia/Seoul 응답 슬롯 및 일정, DB timestamptz(UTC 표준), API 출력 ISO 8601 +09:00 및 외부 시간 표시 KST; API 입력은 오프셋 필수 |

### 2.3 릴리스 경계

- **v2 — 결제/구독**: Toss 자동결제 계약, 빌링키, 결제/청구 대사, 요금제 및 권한 한도, 카드 교체, 갱신·해지·환불·실패 정책. v1 사용량 원장을 기반으로 설계하되 실제 가격은 파일럿 원가 검증 후 확정한다. 다른 기능 확장 금지.
- **v3 — 기능 확장**: 복수 repo, GitHub Projects v2, 워크스페이스 다인 역할/초대 및 Studio 좌석/추가 좌석 과금, 워크스페이스 전체 집중, 이메일/푸시 Digest, 알림톡, 스크린샷 AI 분석, 견적·change order·계약서 PDF 추출, 포트폴리오 변환, Linear/Notion 연동, 수동 진척 전용 프로젝트, 다중 승인/강화 전자서명. 각각 수요/보안/원가/마이그레이션 검증 후 도입한다.
- MVP에는 위 후속 기능의 가짜 버튼, 선구현 테이블, 비활성 결제 코드, 노출되지 않는 결제 API, 미래 기능 전용 의존성을 두지 않는다. 확장성을 위해 workspace/project 안정 ID와 모듈 경계만 유지한다.

### 2.4 KPI 및 파일럿 검증 (초기 목표, 실측 아님)

파일럿 개발자 5명(각 1개 실프로젝트), 기존 1주 기준선 대비 베타 2주 이상 관찰. 개인 메시지 본문을 분석 이벤트에 저장하지 않는다. 표본이 작으므로 사업성을 확정하지 않는다.

| 지표 | 정의 | 초기 성공 목표 |
|---|---|---|
| 온보딩 성공률 | repo 연결+기준선 확정+공유 링크 발급 / 시도 개발자 | 4/5 이상 |
| 카톡→포털 전환 | 유효 포털 세션 / 개발자가 공유 완료 기록한 프로젝트(프로젝트별 방문 여부, 전달 대비 개인 전환율은 산출 불가) | 4/5 프로젝트 방문 |
| 브리핑 발행률 | 발행 완료 / 예정된 초안 기간(작업 없는 기간 제외) | 80% 이상 |
| 접수 성공률 | SUBMITTED 도달 / 접수 시작(취소·만료 포함) | 80% 이상 |
| 재촉 변화 | 개발자 자기기록의 주간 진행 문의 수, 이전 대비 | 중앙값 20% 감소 가설 |
| AI 수정률 | AI 제안 대비 개발자 최종 판정/요약 수정 건수 / 검토한 항목 | 측정 후 개선 기준 설정; 안전 실패 0 목표 |
| 검수 완료율 | 승인 완료 / 실제 발행한 검수 요청(철회 제외, 동일 버전 단위) | 80% 이상 또는 표본 부족 명시 |
| AI 원가 | 모델별 토큰·요청 비용/활성 프로젝트/월 | 예산 한도 이내, v2 가격 입력값 |

## 3. 시스템 아키텍처

### 3.1 스택 및 구성

Python 3.12, FastAPI, Pydantic v2, SQLAlchemy Async 2.x, Alembic, PostgreSQL 16, Redis, ARQ, React/Vite/TypeScript SPA, S3 호환 private storage, WeasyPrint, 트랜잭션 이메일 공급자, 승인된 LLM. 버전은 lockfile에 고정하고 배포 전 CVE·호환성 점검. 단일 리전/관리형 DB 권장, 단일 서비스 모노레포(마이크로서비스 불필요). API와 작업 워커는 프로세스 분리, PDF는 별도 네트워크 차단 렌더 프로세스.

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

DB가 업무 상태 및 작업 원장 진실의 원천. Redis는 유실될 수 있는 실행 가속 계층(로그인·포털 세션 권한은 DB에서 최종 확인). SPA는 API와 동일 origin으로 배포. HTTPS/HSTS, CORS 기본 불허, CSRF 검증 적용. 수평 확장 시 DB 락·고유 키·lease 사용, 메모리 전용 락 금지.

### 3.2 디렉터리 및 책임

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

**개발 환경 및 저장소 운영** (`PRD_REVIEW_V2.md` Q01~Q03, Q05, Q07, Q18~Q19)

- 로컬 PG16·Redis는 Docker Desktop + compose 사용. 설치는 별도 승인 후 진행하며 Windows 가상화·WSL2 사용 가능 여부는 미확인. PDF 렌더러는 개발·운영 모두 컨테이너에서 별도 프로세스로 실행.
- 백엔드 uv(Python 3.12), 프런트 npm; 개발 포트 8000·5173, DB `quietbridge_dev`, 테스트 DB `quietbridge_test` (`work/PROJECT.md` 기입값).
- 개발용 KMS는 로컬 키 파일 기반 envelope, S3는 MinIO, 메일은 Mailpit으로 어댑터 뒤에서 대체(compose). 개발용 GitHub App은 사용자가 직접 등록하며 웹훅 중계 도구는 S2 직전 재확인.
- 첫 커밋은 `main` 브랜치, 이후 작업 단위 브랜치. 커밋은 사용자 요청 시에만 수행.

### 3.3 지속성 및 외부 작업 공통 규약

1. 트랜잭션에서 도메인 변경과 outbox를 함께 commit; API는 commit 후 성공 응답. 웹훅은 서명 검증·허용 필드 추출·inbox insert와 처리 job(`dedupe_key=webhook:{delivery_id}`)을 함께 commit 후 ACK(200). inbox는 QUEUED → PROCESSED/DEAD 수신 기록만 관리하고 처리는 `jobs`의 lease/attempt/lease_token 공통 규약에 위임한다. 중복 delivery ID는 같은 결과로 ACK. 원문 body는 서명 검증 메모리에서만 사용하고 로그/DB 저장 금지.
2. 스케줄러가 DB에서 `FOR UPDATE SKIP LOCKED`로 작업을 claim하고 lease 만료/attempt를 기록. Redis 큐 유실 시 DB sweeper가 다시 enqueue. 큐 메시지는 작업 ID만 포함. 처리 전 lease와 현재 도메인 상태를 검증. 오래된 lease 보유자가 결과를 덮지 않도록 `lease_token` 조건부 갱신.
3. 내부 결과는 작업별 dedupe key와 조건부 전이로 한 번만 적용. 외부 API는 exactly-once 보장으로 표현하지 않는다. 타임아웃으로 결과 불명인 Issue 생성은 `UNKNOWN` 후 원격 대사/수동 확인 전 자동 재호출 금지. OTP 메일 발송 작업 재시도는 같은 challenge의 암호문 삭제 전까지만 가능하며 만료/사용/철회된 challenge는 보내지 않는다. 사용자 재발송은 §4.2에 따라 새 challenge를 발급한다.
4. 재시도: 외부 429/일시 장애는 Retry-After 존중, 지수 백오프+jitter(최대 5회, 24h); 영구 4xx/정책 거부는 즉시 FAILED. AI는 별도 최대 2회 총 호출, §8. PDF 최대 5회. DLQ 상태/오류 코드는 운영자에게 노출(개인정보 제외), 수동 재시도는 동일 작업 키를 보존. 성공 작업/수신함 보존 30일(ai_runs 참조 작업은 §10.2 예외), 처리 중·실패는 해결 전 자동 삭제 금지.
5. 파일 업로드는 DB STAGED 레코드 먼저 생성 → 크기/형식 검증 후 저장 → DB READY 반영. 실패·중단 파일 24h 내 정리. 도메인에서 READY asset만 참조. 객체 키는 UUID 기반 비밀 아닌 값, 버킷 공개 ACL 차단. 승인 증빙 파일은 §5.4/§10 별도 보존.

## 4. 인증·인가·테넌트·상태 규칙

### 4.1 권한 매트릭스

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

모든 URL ID는 인증 주체의 workspace/project 하위에서 조회 (`WHERE workspace_id=:ws` 또는 `project_id=:pid`와 상위 관계 조인). 부모→자식 소속 확인 및 복합 FK를 함께 적용. 다른 테넌트 또는 다른 프로젝트 객체는 404, 유효 주체의 금지 행위는 403. Worker는 DB 작업의 scope를 재검증; 클라이언트가 지정한 scope를 신뢰하지 않는다. 서비스 운영자 접근은 break-glass 승인·시간제한·감사, 일반 제품 관리자 UI 없음.

### 4.2 개발자 및 포털 세션

**개발자:** GitHub App 사용자 인증(OAuth 웹 흐름) 사용; 계정 식별은 불변 GitHub user ID. OAuth state 256bit, 세션/시도에 바인딩, 10분·일회용, 지원되는 PKCE(S256) 사용; callback의 code 재사용 금지. GitHub App의 primary·verified 이메일을 확인해 연락용으로 저장; 이메일은 계정 식별·병합에 사용하지 않는다. MVP에서 별도 이메일 검증 경로는 구현하지 않으며 해당 검증 이메일이 없으면 로그인 거부 및 안내. `beta_allowlist`의 GitHub user ID로 허용 여부를 확인한다. 임시 GitHub user access token은 설치 권한 확인 후 폐기(보관 필요 시 KMS 암호화·최소 수명, 로그 금지); 운영 API는 installation token 사용. JWT 대신 폐기 가능한 opaque 세션을 선택한다(랜덤 256bit, DB SHA-256만 저장, 쿠키 HttpOnly/Secure/SameSite=Lax, 12h idle/7d absolute). 로그아웃/계정 탈퇴 즉시 철회. 상태 변경은 Origin allowlist 및 CSRF 토큰(세션 바인딩) 확인. GET은 조회 전용; OAuth callback만 일회용 state 확인 후 로그인 성립.

**포털:** 공개 URL `/p/{public_id}#t={secret}`. `public_id`는 식별자(UUID)이지 권한 아님. 비밀은 256bit CSPRNG. fragment는 일반 HTTP 요청/리퍼러에 포함되지 않으며 SPA가 same-origin POST `/api/v1/portal/{public_id}/session/exchange` body로 전달하고 URL fragment 제거(`history.replaceState`). 페이지 GET은 아무 프로젝트 데이터도 제공하지 않고 공용 OG 문구만 제공. 카톡 인앱 브라우저 fragment 보존을 실제 테스트; 실패 시 복사 링크 직접 입력 또는 비밀 붙여넣기 UI(쿼리스트링 fallback 금지). 웹 서버·APM body 수집 금지. TLS 필수. 요청 body의 secret을 클라이언트/서버 로그에 기록하지 않는다.

- 원본 링크는 반복 공유를 위해 해시와 **별도 KMS envelope 암호문**을 저장한다. Owner 명시적 '링크 복사' POST에서만 복호화, 감사 기록, no-store 응답. 일반 프로젝트 GET에는 prefix/활성 여부만 반환. KMS unavailable이면 기존 링크 복구/공유 실패 안내; 회전은 KMS 복구 후.
- 프로젝트 행 잠금으로 활성 token 한 개, 회전 시 이전 token revoked + 해당 portal session/OTP challenge 철회 후 새 token 발행. 매 요청 DB 토큰 상태 확인으로 즉시 차단. in-flight mutation은 프로젝트 행 잠금 후 재검증; 회전 commit 이후 이전 토큰으로 업무 변경 불가. 승인 기록과 요청 receipt 자체는 회전으로 삭제되지 않는다.
- Portal session: 256bit opaque hash, 쿠키 경로 `/api/v1/portal/{public_id}`, 별도 개발자 쿠키 이름, idle 24h/absolute 7d, 토큰과 project에 바인딩. CSRF/Origin 검증. token 자체 만료 90일(Owner 재발급 필요), 완료/보관은 읽기 전용, Owner 폐기 또는 보존 종료 시 차단. `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, 제3자 분석/광고/외부 이미지 금지. 이미 다운로드한 파일·복사된 텍스트는 회수 불가.
- 개별 요청: 접수 시작 시 `request_id`와 독립 256bit receipt secret 발급(해시 저장), `/p/{public_id}/requests/{rid}#r={secret}`로 1회 표시 및 복사. 브라우저에서는 receipt를 교환해 현재 project session에 해당 요청 grant를 등록한다. 이후 조회에는 두 권한 모두 필요. 다른 기기에서는 새 공용 포털 링크를 먼저 열고 receipt 링크를 사용한다. 토큰 회전으로 기존 session grant 무효화, receipt secret은 신규 활성 포털 세션에서 재교환 가능. 조회/변경 시 grant의 receipt_hash_at_grant와 현재 receipt_hash 및 폐기 상태를 매번 비교한다. 분실 시 Owner가 신원을 자체 확인한 후 기존 receipt 폐기·재발급하고 직접 전달(감사); 공개 목록 없음. 공유 receipt 링크 소지자는 그 요청을 조회할 수 있다는 안내 필수. 민감 첨부 및 내부 판정은 포함하지 않는다. 접수 중 취소/만료 후 receipt 무효.
- 검수 OTP: 지정 이메일을 외부에 그대로 노출하지 않고 마스킹. 6자리 CSPRNG 코드, 서버 pepper HMAC, 10분·최대 5회 시도, 재발송 60초 및 시간당 3회/프로젝트·이메일·IP 제한. 사용자 재발송은 새 challenge 발급 및 이전 challenge 무효화로 처리하며 60초 간격·시간당 3회 한도를 공유한다. 발송 작업 재시도와 구분한다(§3.3). project/session/review/목적(APPROVE, DOWNLOAD)/이메일에 바인딩. APPROVE 검증은 승인·반려 트랜잭션 안에서 단일 사용; DOWNLOAD는 인증 후 해당 session의 10분 다운로드 grant(승인자 이메일 당시 스냅샷 일치). 별도 승인 로그인 없음. 회전/지정자 변경/검수 철회 시 challenge 폐기. 사서함 소유 확인일 뿐 계약상 권한은 Owner가 지정·확인해야 한다.

### 4.3 상태 전이 총칙

| 엔티티 | 상태 및 전이 | 금지/실패 처리 |
|---|---|---|
| Project | DRAFT → ACTIVE → PAUSED ↔ ACTIVE; ACTIVE/PAUSED → COMPLETED → ARCHIVED; DRAFT → DISCARDED | DRAFT는 공개/접수 불가; DISCARDED는 종단·읽기 불가·목록 제외, completed_at NULL 유지, 물리 삭제하지 않음; ACTIVE만 신규 요청/검수/발행·집중 및 검수 승인·반려·APPROVE OTP 발급 가능; PAUSED 읽기 및 기존 요청 조회·증빙 다운로드, Owner 기존 회신/철회만. READY 검수 버전은 유지하여 RESUME 후 진행(승인·반려·APPROVE OTP 금지는 §7.6); 종료는 활성 검수·미완료 접수/외부 작업 정리 필요; 보관은 읽기 전용 |
| GitHub connection | PENDING → CONNECTED ↔ STALE; → REVOKED; 재검증 후 CONNECTED | CONNECTED에서만 쓰기 허용(PENDING/STALE/REVOKED 차단); STALE은 권한 재검증 필요 상태로 권한 이벤트에 의해서만 전이. 동기화 지연은 별도 표시 플래그로 쓰기 차단하지 않음; 공개 기존 발행 기록 유지, 최신성 안내 |
| Baseline | DRAFT → CONFIRMED → SUPERSEDED(신규 확정 시) | 확정 내용/항목 수정 금지; 새로운 version 작성 |
| Focus | 활성은 현재 시각이 [starts_at,ends_at)이고 조기 종료 없음 | 만료/stop 후 표시 제거; 새 시작 시 기존 종료 |
| Briefing | DRAFT → PUBLISHED; DRAFT → DISCARDED | 공개본 수정/삭제 금지(보안 철회 시 별도 event), 정정은 별도 발행 |
| Request(parent) | INTAKING → SUBMITTED → TRIAGING → PENDING_REVIEW 또는 ANALYSIS_FAILED → PENDING_REVIEW(수동/재시도) → CLOSED | INTAKING → EXPIRED/CANCELED; SUBMITTED 단계부터 원문 수정 금지; AI 재시도는 Owner 최종 판정 이후 덮어쓰기 금지 |
| Request item | OPEN → DECIDED → CLOSED | 확정 전 수정/분리 가능, 확정 후 정정 이력 append-only; 회신/Issue 상태 독립 |
| Issue operation | QUEUED → RUNNING → SUCCEEDED/FAILED/UNKNOWN; FAILED → QUEUED(안전한 재시도) | UNKNOWN은 원격 조회/Owner 확인 후 SUCCEEDED 또는 안전한 재시도; 모호하면 자동 생성 금지 |
| Review version | READY_FOR_REVIEW → CHANGES_REQUESTED/WITHDRAWN/APPROVED | 종결 버전 불변; 재요청은 새 버전. 동시 승인/반려는 한 전이만 성공 |
| PDF artifact | PENDING → GENERATING → READY/FAILED; FAILED → PENDING | 승인 상태와 독립; 성공 PDF 변경 금지; FAILED 재시도는 같은 행·generation 유지; READY 이후 무결성 사고 재생성만 새 generation 행 사용, 동일 스냅샷/템플릿 버전 및 결과 파일 별도 기록 |
| Job | QUEUED → RUNNING → SUCCEEDED/RETRY/DEAD | lease fencing; 중복 도메인 반영 금지 |

`updated_at`은 DB trigger(가변 테이블) 또는 명시적 트랜잭션 값; 불변 이벤트는 `created_at`/`signed_at`만. 모든 변경에 idempotency key 및 필요한 `expected_version` 또는 If-Match를 사용. 동일 key+동일 요청 hash는 동일 결과, 다른 payload는 409. 비밀/OTP 포함 요청의 hash는 서버 비밀키 HMAC-SHA256으로 계산하며 평문·단순 OTP hash를 저장하지 않는다. 사용자 변경은 도메인 상태/권한 확인 후 commit. 동시 수정은 409 후 최신 데이터 재조회.

## 5. 핵심 기능별 구현 계약

### 5.1 M0 — GitHub 연동, 공개 항목, 계약 기준선

**연동 및 동기화**

- GitHub App: repository `Metadata: read`, `Issues: read/write`, `Pull requests: read`; 계정 권한 `Email addresses: read`; `Contents` 미요청. Projects v2/organization 권한 제외. 이 권한이 소스코드 접근 자체를 불가능하게 하지는 않는다. PR 변경 파일/patch 조회 가능성이 있으므로 앱에서 **코드를 수집·저장·전송하지 않도록** 보장하는 정책을 적용한다. 보안 PoC 통과 전 NDA 보장 표현 금지.
- 설치: Owner 인증 후 서버 발급 state(10분·1회, workspace/user 바인딩). callback의 installation_id를 신뢰하지 않고 GitHub App user access token으로 `/user/installations` 및 `/user/installations/{id}/repositories`를 조회하여 해당 사용자에게 연결된 설치와 선택 repo 권한 확인. 사용자 GitHub ID와 기존 로그인 ID 일치 확인, 선택 repo 관리/쓰기 권한 확인; 설치 상태/앱 ID도 서버 검증. 해당 repo로 좁힌 installation token 발급·메모리 캐시, 만료 전 갱신; private key KMS/secret manager 관리. 한 installation은 한 workspace에 귀속(MVP); 동일 설치를 다른 workspace에 연결하는 것은 금지. 다른 GitHub 조직 설치 권한이 필요하면 조직 관리자에게 설치 요청 후 다시 확인.
- 프로젝트 생성 DRAFT → repo 초기 sync 완료 → Owner가 공개 이슈/마일스톤과 기준선 직접 확정 → ACTIVE·포털 링크 발급(한 활성 프로젝트 제약). repo 교체는 ACTIVE 이후 금지; 연결 권한 복원만 가능. 새 repo는 새 프로젝트로 등록.
- 허용 API/필드: 설치/repo 식별·권한 확인; `/repos/{owner}/{repo}/milestones`, `/issues`, `/pulls` 목록 및 단일 GET, Issue 생성 POST, 생성 결과 대사용 Issue 조회. 목록 pagination 전체 처리. repo ID, issue/PR number·node ID, title, state/state_reason, labels(이름), milestone number, updated_at/closed_at/merged_at, GitHub URL(개발자용)만 저장. Issue 본문/PR 본문, 댓글, diff/patch, files/contents/commits/logs, 첨부 파일 다운로드는 기본 수집 금지; Issue 생성 시 Owner가 승인한 텍스트만 외부 전송. GitHub 응답에 포함된 본문 등 비허용 필드는 즉시 폐기. Issue list의 `pull_request` 포함 항목은 Issue 집계 제외. PR은 독립 진행률 항목 아님; 필요한 연결 정보는 개발자 확인/선택으로 제공하며 자동 연결 추측 금지.
- 웹훅 `X-Hub-Signature-256` 원시 body HMAC-SHA256 constant-time, `X-GitHub-Delivery` unique, event/install/repo 매핑 검증, 허용 필드만 inbox 저장. 설치가 아직 귀속되지 않은 설치 이벤트는 민감 payload 없이 수신 상태만 기록하고 연결 검증 후 전체 sync. 설치 해제/일시정지, 저장소 추가/제거, repo rename/transfer, issue/milestone/PR 변경에 반응. 순서 역전·누락 방지 위해 현재 GitHub 원본 조회 후 upsert, `source_updated_at` 비교; 같은 시각 충돌은 원본 조회를 우선. 삭제 또는 full sync에서 실제 누락 확인한 항목은 tombstone, 기존 baseline·증빙 FK 보존. 성공한 full sync 종료 시점에만 누락 확인; 부분 실패에서 일괄 삭제 금지.

| 이벤트 | 처리 |
|---|---|
| issues opened/edited/closed/reopened/labeled/unlabeled/milestoned/demilestoned/deleted 등 | 최신 원본 필드로 갱신; 삭제 tombstone; 완료→재오픈 반영 |
| pull_request opened/edited/closed/reopened 등 | 최신 원본 갱신, merged_at 확인; closed-unmerged는 완료 아님 |
| milestone created/edited/closed/opened/deleted 등 | 내부 메타 갱신; 고객 표시명/검수 상태 자동 변경 금지 |
| installation / installation_repositories / repository | 권한 재검증, suspend/remove/repo 불가 시 STALE/REVOKED 및 쓰기 중단; rename은 ID 유지 |
| 누락/429/장애 | 15분 증분 재동기화(중복 허용 overlap 5분), 매일 전체 대사; rate limit 및 Retry-After 준수; 실패 delivery 재전송 수집 작업; 마지막 성공 표시 |

sync cursor는 완전 성공한 범위만 전진. 초기·전체 sync는 현재 상태 재구성; 브리핑용 `github_item_events`는 실제로 관측된 변경 이벤트만 기록하고 과거 발생 시각을 추정하지 않는다. 누락 구간은 '동기화 복구 후 확인'으로 표현, 모든 GitHub 이벤트의 완전 복원을 보장하지 않는다. 마지막 성공 30분 초과는 `last_sync_at` 기반 표시 전용 stale 플래그로 계산하며 쓰기를 차단하지 않는다. `STALE`은 설치 일시정지·repo 접근 불가 등 권한 재검증이 필요한 경우에만 사용하며 권한 해제는 즉시 REVOKED, 복구 후 전체 대사. 워커는 GitHub write 직전 프로젝트/연동 상태를 재검증하고 CONNECTED일 때만 쓰기 허용.

**공개 계약 기준선**

- GitHub 캐시는 변경 가능한 기술 기록이고 계약 기준선은 별도 버전. `baselines`와 `baseline_items`의 확정 스냅샷에는 계약 요약, 제외 조건, 수정 한도, 공개 여부, Owner가 검수한 고객용 항목 제목 및 마일스톤 매핑을 보존한다. 최초 import의 모든 신규 이슈는 미선택·비공개; 자동 계약 포함 금지.
- Owner가 DRAFT를 선택/검토 후 CONFIRMED. 최초 DRAFT 생성 시 서버가 `change_reason`="최초 계약 기준선", `revision_policy`=""로 설정하며 Owner는 확정 전 수정 가능. 최초 버전은 원계약; 후속 버전은 실제 합의된 변경만 반영(변경 사유 필수), 기존 버전은 SUPERSEDED. 각 요청 분석/최종 판정은 사용한 baseline version과 근거 항목 ID를 고정. 신규 변경 합의 전 AI OUT_OF_SCOPE는 추가 협의 제안일 뿐 계약 변경 아님.
- 공개 정책은 `github_items.client_visible` 및 `client_title`을 Owner가 명시적으로 설정하고, 기준선의 `public_at_confirmation`은 확정 당시 값을 고정. 실시간 공개는 현재 공개 플래그와 기준선 공개 여부를 모두 충족해야 한다. 내부 기술 제목/labels/URL은 포털에 반환하지 않는다. 브리핑 초안 입력도 공개 승인된 데이터만. 마일스톤은 별도 `client_visible` 및 승인된 고객명; 공개되지 않은 상위 마일스톤의 항목은 진행률/브리핑에서 제외. 공개 여부 변경은 이후 뷰/초안에 적용; 이미 발행된 기록은 자동 재작성하지 않으며 유출 사고 시 별도 공개 철회 이벤트. 증빙은 승인 권한에 한해 기존 보존. 숨김 후 기존 고객이 본 자료를 회수할 수 없음을 안내한다.
- 고객용 진행률: **최초 확정 기준선에 포함된 공개 Issue 중 현재도 공개 가능한 업무**를 고정 후보로 삼음. 분모 N = 해당 후보(현재 공개 및 공개 마일스톤 조건 충족, 삭제 tombstone 포함), 분자 C = 현재 GitHub `closed` 및 `state_reason=completed`인 삭제되지 않은 Issue. duplicate/not_planned, 완료 사유 NULL, reopened, deleted는 완료 아님; PR 제외. `round(100*C/N)`(half-up). N=0 → `progress=null`, '진척 산정 전'. 현재 숨김/공개 변경으로 N 변경 가능(보안 우선); UI에 '공개된 원계약 항목 완료율' 및 C/N, 숨김으로 수치가 변할 수 있음을 안내. 추가 합의 작업은 별도 마일스톤/브리핑으로 표시(원계약 분모 변경 없음). 최신 sync 실패 시 마지막 성공 상태 기반 수치와 기준 시각, 최신성 경고. GitHub 완료가 고객 검수 승인이나 납품 완료를 뜻하지 않는다. 기준선 확정 화면에는 "완료 사유 없음(NULL)으로 닫힌 이슈 n건" 경고, Owner 화면에는 "삭제된 원계약 항목 n건" 안내를 표시한다.

### 5.2 M1 집중 모드 / M2 브리핑

**집중 모드**

- ACTIVE 프로젝트에서 Owner가 고객용 집중 라벨(1~140자), 종료 예정, 다음 확인 예정(미래 시각) 설정. `ends_at > starts_at`, `next_reply_at >= starts_at`; 최대 24h 세션. 현재 시각 기반 계산, DB 프로젝트 row lock으로 이전 미종료 세션을 종료하고 새 세션 생성. stop은 멱등. 만료는 job에 의존하지 않는다.
- 정기 확인 슬롯은 요일(ISO 1~7), KST 시각(분 단위), 프로젝트별 최대 14개. 휴일 달력 자동 적용 없음; Owner가 단일 휴무 기간(`away_starts_at`, `away_ends_at`: 둘 다 NULL 또는 둘 다 값)과 예외 공지(`response_notice`)를 수동 설정. 휴무 기간 내 정기 슬롯은 다음 확인 시각 계산에서 제외하고 포털에 공지 표시. `next_check_at`은 집중 중이면 `focus.next_reply_at`, 아니면 휴무 기간을 제외한 다음 정기 슬롯, 둘 다 없으면 null 및 '확인 예정 시간 미설정'. 집중 중 next_reply_at 경과 시 '예정 시간이 지났습니다. 순차 확인 중' 표시; 확정 답변 시각처럼 보이지 않게 표현. 집중 중에도 접수 가능하고 미확인 수는 SUBMITTED 이후 `seen_at IS NULL` 카운트; Owner 상세 열람 시 seen. 이메일/푸시 보류 큐는 존재하지 않음. 작업이 집중 종료 시 사라지지 않는다.

**브리핑 기간 및 발행**

- Project별 ISO 요일·KST 0~23시 발행 예정. 1h 전 초안 스케줄(00시 예정은 전날 23시). 스케줄러 매분, job key `briefing:{project_id}:{scheduled_at_utc}`. 놓친 예정 시간은 다음 실행 때 최근 1회 보충; 여러 미발행 기간은 하나의 열린 초안으로 합친다. 한 프로젝트 DRAFT 최대 1개. 열린 초안이 있으면 수동 공지·정정 브리핑 생성은 409로 거부하고 "기존 초안을 발행 또는 폐기" 안내. `period_start`는 마지막 정정이 아닌 PUBLISHED의 `period_end`(최초는 최초 baseline 확정 시각), `period_end`는 초안 수집 cutoff. `[start,end)`의 관측 이벤트 + 현재 공개 진행 중 항목을 구분. 시간 범위와 관측 변경 ID를 저장. 관측 이벤트 insert와 cutoff 확정은 동일 project lock을 획득해 직렬화하고, observed_at은 lock 획득 후 DB clock_timestamp()로 정한다. 생성 시 [start,end) 대상 source를 먼저 고정하고 AI 호출은 commit 이후 실행한다. DB 잠금으로 동시 초안 생성/발행 방지. 발행 지연 동안 추가 발생한 이벤트는 다음 기간 대상; 초안 재생성 시 cutoff 확장·revision 증가, watermark는 일반 브리핑 발행 성공 때만 전진(정정 제외). 빈 기간은 '변경 없음'으로 기록(무의미한 자동 AI 호출 없음), Owner가 수동 공지(`mode=manual`) 발행 가능(일반 브리핑과 같은 기간 규칙, 발행 시 watermark 전진); 폐기 시 watermark 유지.
- AI는 공개 고객용 제목/허용된 상태 변화·Owner가 쓴 공개 다음 계획만 사용. `closed completed` 이슈만 완료 후보, PR merge는 근거일 뿐 이슈 완료/배포 보장 아님; 재오픈은 진행 중, 미병합 PR은 완료 제외. 근거 없는 배포·개발률·날짜·약속 금지. 초안은 편집 가능, 공개 입력 항목 ID 및 revision 기록; 발행 시 공개 필터/입력 revision 재검증. 이미 숨김 처리되거나 sync 정보가 바뀐 자료는 재검토/재생성 요구.
- PUBLISHED 내용과 공유 문구는 해당 시점 고정(버전, Owner, 공개 근거, 공개 스테이징 URL, 승인 문구). 카톡 공유 텍스트는 발행된 본문/검토된 공개 요약에서 생성·Owner 확인, 포털 링크는 저장하지 않고 복사 시 현재 링크 삽입(회전 후 새 링크); 비밀을 LLM·브리핑 DB에 보내지 않는다. 복사 실패 시 선택 가능한 일반 텍스트 제공. 발행 ≠ 카톡 전송; Owner가 `공유 완료` 수동 기록, 미공유 상태 배지/리마인더(인앱). 정정은 별도 정정 브리핑(`correction_of`로 원본 참조, watermark 불변); 공개 철회는 append-only `briefing_withdrawals`와 사유, 공개 목록/공유 차단. watermark는 되돌리지 않는다.

```mermaid
sequenceDiagram
  participant G as GitHub
  participant A as API
  participant P as PostgreSQL
  participant W as Worker
  participant L as LLM
  participant D as Owner
  G->>A: Signed event
  A->>P: Durable inbox + processing job commit
  A-->>G: 200
  W->>G: Fetch allowed metadata
  W->>P: Upsert / observed events
  W->>P: Claim scheduled draft key
  W->>L: Approved public data only
  L-->>W: Structured draft
  W->>P: Save DRAFT or manual fallback
  D->>A: Edit / publish(expected revision)
  A->>P: Freeze publication / advance watermark except correction
  D->>A: Copy current link + published text
```

### 5.3 M3 — 요청 접수 및 스코프 방어

**접수·개별 조회**

1. Visitor가 자유 입력(1~4,000자) 및 선택 이미지(최대 3개, 각 5MiB)를 제출. 이미지 없이 텍스트 필수. 접수 시작 시 INTAKING 원문과 receipt 먼저 저장, 첨부 READY 참조; `receipt`는 §4.2. 최초 session grant도 동일 트랜잭션으로 생성. 접수 시작 응답은 201 및 질문 작업 상태; AI는 별도 outbox. Owner 수동 등록(카톡으로만 들어온 경우)은 고객이 제공한 내용과 `source=OWNER_MANUAL` 명시, 즉시 SUBMITTED; receipt 직접 전달 가능.
2. 질문은 최대 한 번의 AI 질문 라운드(0~2문장), 고객 응답 한 번(최대 2,000자). 질문 대기 중에도 '바로 전달' 가능; timeout 15초 UX 이후 고정 질문 또는 skip, 이미 접수된 경우 늦은 AI 출력 폐기. 시작 후 24h 미제출은 EXPIRED, 취소 가능. 새로고침 복구는 grant 기반. `submit`은 답변 또는 skip을 받아 원문·답변 동결하고 SUBMITTED 전이 및 분석 작업 생성(한 트랜잭션). 중복 submit은 동일 결과. AI 장애/한도 초과도 접수 차단 금지. 요청별 원문·첨부는 다른 Visitor에게 노출 금지.
3. 개발자용 분석: TRIAGING → PENDING_REVIEW / ANALYSIS_FAILED. 확정 baseline 버전, 승인된 계약 항목 및 제외 규칙, 수정 잔여량, 원문/추가 답변(마스킹)을 전달. `request_items`에 AI 제안 여러 개(최대 10개) 생성, 원문 위치/요구·긴급도·기한 유지. 실패 시 원문 기반 수동 항목 1개 이상 작성 가능. Owner가 분리/병합/수정하고 항목별 최종 판정. 감정 순화 결과는 TRIAGE `public_summary`(고객용)와 항목 `summary`(내부)로 저장·표시하며 감정 점수 필드는 만들지 않는다. 내부 분석 결과는 공개 회신에 자동 복사 금지.
4. 항목별 판정 `IN_SCOPE/OUT_OF_SCOPE/NEEDS_CLARIFICATION`, 근거/기준선/수정 횟수(0 또는 1) 기록. `scope_decisions` append-only(정정은 신규 revision). 최초 확정 이후 AI 재실행이 Owner 결정을 덮을 수 없다. 버그 수정·확인 질문·범위 외·단순 문의는 원칙 0; 계약상 포함된 고객 변경에만 Owner가 1회 차감. 계약서와 다른 규칙은 baseline에 명시. `revision_ledger` delta +1/-1, 결정 ID 기준 고유 이벤트, 취소/정정은 상쇄 기록, 같은 트랜잭션에서 project lock으로 합계 0~현재 확정 한도 보장. 새 기준선은 기존 사용량 유지; 한도 하향이 사용량보다 적으면 확정 금지.
5. Owner가 항목별 공식 회신을 확인하고 발행. `request_messages`의 append-only 기록으로 수정/추가 협의 보존(Owner만 발행; 클라이언트 추가 의견은 새 요청으로 접수, 채팅 미지원). 공개 DTO는 해당 receipt 권한의 구조화 요약 및 공식 회신, 고객용 처리 상태만. 판정 사유·비용 추정·원문 감정 점수·GitHub 내부 링크 미노출. OUT_OF_SCOPE는 일정/견적 협의 안내까지, 비용·계약 변경 자동 확정 없음.
6. Issue 생성은 DECIDED 항목에서 Owner가 텍스트 미리보기/확인 후 수행. scope IN_SCOPE만 기본 허용(OUT_OF_SCOPE는 합의된 새 기준선으로 재판정 후 생성). Issue에 UUID 기반 안정적 HTML comment marker `<!-- quietbridge-operation:... -->`를 포함해 원격 대사. 전송 전 project/repo/권한·최신 decision을 확인. `issue_operations` 고유(item_id)와 외부 번호/URL 저장. 성공 이후 중복 호출은 동일 연결 반환; 타임아웃/응답 불명은 UNKNOWN, 대상 repo의 Issue 목록 및 marker 조회 후 1건이면 연결, 0건이라도 원격 미반영이 확실하지 않으면 수동 확인, 2건 이상 운영자 경보. 안전성 우선으로 중복 생성 방지(원격 exactly-once 보장 불가). 기존 이슈에 연결하는 수동 대사 기능은 Owner의 명시 검증 필요. 회신 발행은 별개 API/작업이며 Issue 실패로 회신을 롤백하지 않는다.
7. 모든 항목 CLOSED 및 미완료 외부 작업 없음 → parent CLOSED. CLOSED 고객 조회 가능(보존기간 내); 추가 요청은 새 receipt. 고객은 원문을 편집/삭제하지 못하나 개인정보 요청 절차 제공.

```mermaid
flowchart LR
  I[INTAKING: 원문/receipt 저장] -->|답변 또는 skip| S[SUBMITTED]
  I -->|취소/만료| X[CANCELED / EXPIRED]
  S --> T[TRIAGING]
  T -->|성공| P[PENDING_REVIEW]
  T -->|실패| F[ANALYSIS_FAILED]
  F -->|수동 항목 또는 재시도| P
  P --> O[항목별 Owner 판정]
  O --> R[공식 회신 발행]
  O --> G[독립 Issue operation]
  R --> C[모든 항목 종료 후 CLOSED]
  G --> C
```

### 5.4 M4 — 검수 버전 및 라이트 증빙

- Owner가 공개 마일스톤에서 검수 요청 작성. 해당 마일스톤의 `client_title`·`client_description`을 복사한 고객용 제목/설명, 포함 기능 ID·고객용 제목과 완료 상태, 체크리스트(1~30개), 검수용 HTTPS URL, **배포/빌드 식별값**(Owner 입력, 예: CI build ID/배포 SHA), 코드 상수(`consent_version` → 문구 2개)에서 가져온 필수 동의 2개 전문(미등록 버전은 422), 지정 승인 이메일, 당시 baseline version을 저장. URL은 허용된 HTTPS 링크만 표시하고 서버가 fetch하지 않는다. 배포 ID는 자체 진술이며 코드/배포 실체에 대한 독립 검증이 아님을 표시. 승인 전 Owner가 지정 이메일 권한을 계약상 확인.
- 동결 시 고객용 제목/설명 및 동의 전문을 포함한 `review_versions` payload와 SHA-256을 저장하고 READY_FOR_REVIEW. JSON 정규화 규칙: RFC 8785 JCS 호환 구현, UTF-8, 날짜 ISO 8601 UTC 고정, 금액/부동소수 미사용, 배열 순서 명시(항목 sort_index+UUID), 해시 소문자 hex. DB JSONB에서 재정규화해 동일 hash 검사. 공개 DTO는 승인 이메일 마스킹, 내부 ID/계약 요약 대신 승인 대상 공개 항목만; 해시는 전체 스냅샷 검증용. 스냅샷의 개인정보 원문은 권한 있는 양측만 접근.
- 고객은 버전 ID 및 hash 확인, 검수 체크리스트(전부 확인), 필수 동의 2개, 이름(1~100), 직급 선택, 이메일 OTP 인증, 캔버스 서명(검증된 PNG, 최대 1MiB) 또는 접근성 대체 방식(이름 입력+명시적 전자적 동의) 선택. 동의 문구 예: '안내된 버전의 기능 동작을 확인했습니다.', '승인 이후 신규 변경은 별도 일정·비용 협의 대상임을 확인합니다.' 법적 권리 일괄 포기 아님. 정확한 체크리스트/문구는 검수 버전에서 읽고, 제출 JSON의 boolean과 항목 ID를 서버 검증. 서명 방법과 동의 표현을 증빙에 명시. 반려는 동일 버전·OTP 인증 후 사유 입력(최대 2,000자), CHANGES_REQUESTED 기록; 승인자는 아니면 반려 사유를 제출할 수 없다.
- 승인: signature asset STAGED→READY, server digest; 대체 동의는 파일 없음. 트랜잭션에서 project 및 review row lock, 활성 token/session/목적 OTP/시도수/만료/버전·hash/마일스톤/승인자/필수 체크 검증, OTP consume, 승인 시각 서버 UTC, 요청 IP(신뢰 프록시 체인만) 및 제한 길이 UA 기록. `signoffs`에 승인 payload + SHA-256 및 review_hash, 서명 digest, 인증 challenge ID, 검수 항목/동의 전문, 확인된 이메일, 승인 방법을 보존. 한 버전 승인 1건 UNIQUE, 승인과 review 상태 전이 및 PDF outbox 동시 commit. 동일 멱등 키/이미 처리된 동일 승인 시 기존 결과 반환; 다른 제출은 409. 파일 실패/DB 롤백 시 STAGED/READY 미참조 파일 정리(READY 서명은 `qb_retention` 전용); 승인 실패 시 다시 제출 가능.
- 내용 변경은 기존 READY 버전 철회 후 새 버전 발행, 동일 row update 금지. 지정 이메일 변경도 새 버전. 승인 완료 후 기능 추가/수정은 신규 버전(과거 APPROVED 기록 유지). 잘못된 승인 정정은 별도 `signoff_notes`에 사유·작성자·시각을 append-only 기록(승인 원본 취소/법적 효력 단정 금지); PDF에도 원본과 별도 정정 기록 표시(원본 PDF 변경 안 함). 마일스톤 표시 상태는 최신 review 기준으로 산출: READY/CHANGES_REQUESTED/APPROVED, WITHDRAWN이면 Owner 수동 PLANNED/IN_PROGRESS로 표시; 과거 승인 기록 별도 확인.
- 증빙 보호: payload append-only, 앱 계정 UPDATE/DELETE 불가; review snapshot과 승인자 변경 불가; PDF artifact 별도 테이블. 제한된 보존 담당 DB role로만 기간 만료 삭제 가능(§10). 객체 버전 관리, private 저장소, 변경 제한·감사. DB 최고 권한까지 공격받으면 hash와 원본 동시 변경 가능; 독립 타임스탬프·전자서명 서비스 없음. '공식 인증/위변조 불가능' 표현 금지. PDF는 승인 기록의 사본이며 법적 대표권·실제 구현 시점·전자서명 효력을 보장하지 않는다.
- 승인 완료 API는 201 및 `signoff_id`, `pdf_status=PENDING` 반환, 즉시 '승인 기록 완료 / PDF 발급 준비 중'. PDF는 고정 WeasyPrint 템플릿, 한글 폰트, escape, 네트워크/파일 접근 차단 custom fetcher(승인된 로컬 폰트·검증된 서명 바이트만 허용), CPU/메모리/시간 제한. UTC/KST·검수 버전·양측 공개 내용·동의·서명·hash·한계 설명 출력. IP/UA는 증빙 DB 내부에만 보관하고 PDF에는 노출하지 않음. artifact digest 및 template_version 저장. 실패해도 승인 유지, FAILED 표시 및 Owner 재시도(같은 행, generation 불변). READY 이후 무결성 사고 재생성은 새 generation 행에 기록하며 `uq_pdf_inflight`로 동시 1건 제한. 승인자 다운로드는 당시 이메일 재인증 grant, Owner는 app 인증. 60초 signed GET URL(파일명 안전·no-store, 유출 시 TTL 동안 접근 가능); 회전·철회 시 새 URL 발급 차단, 엄격한 즉시 회수 요구 시 인증 proxy streaming으로 전환. 파일 해시 검증 실패 시 URL 미발급, 운영자 조사.

```mermaid
sequenceDiagram
  participant D as Owner
  participant A as API
  participant P as PostgreSQL
  participant C as Approver
  participant W as Worker
  participant S as Private Storage
  D->>A: Request review
  A->>P: Freeze version / hash
  C->>A: Read version and request OTP
  A->>P: Challenge + mail outbox
  W-->>C: Email OTP
  C->>A: Signature upload / explicit consent
  A->>S: Validate + private upload
  C->>A: Submit version/hash/checks/OTP
  A->>P: Atomic OTP consumption + signoff + PDF job
  A-->>C: 201 / PDF_PENDING
  W->>P: Claim PDF job
  W->>S: Render / upload / digest
  W->>P: PDF_READY
  C->>A: Reauthenticate / download
  A-->>C: Short-lived URL
```

## 6. 데이터 모델 및 PostgreSQL 16 DDL

### 6.1 ERD 및 데이터 책임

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

원칙: workspace는 결제/협업 확장의 루트, project는 고객 데이터 격리 루트. GitHub installation은 workspace 귀속. 하위 엔티티 간 참조는 `(project_id,id)` 복합 FK 사용. `workspace_members`는 MVP에 불필요하므로 생성하지 않으며 v3에서 owner를 membership으로 마이그레이션. project에 repo 단일 컬럼을 유지하되 v3에 `project_repositories`로 이행 가능하도록 불변 repo ID와 내부 UUID를 구분. 결제 테이블 미포함. 아래 SQL은 **새 빈 DB 기준 마이그레이션 초안**이며 운영 DB 변환 스크립트는 아님. 배포 전 Alembic + 실제 PG16에서 적용/롤백/제약 테스트 필수.

### 6.2 핵심 DDL

```sql
CREATE DOMAIN sha256_hex AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE DOMAIN nonempty_text AS text CHECK (length(btrim(VALUE)) > 0);

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  github_user_id bigint NOT NULL UNIQUE,
  email text NOT NULL, -- primary·verified 연락용 이메일; 계정 식별·병합에 사용 금지
  name nonempty_text NOT NULL,
  disabled_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE beta_allowlist (
  github_user_id bigint PRIMARY KEY
);

CREATE TABLE workspaces (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_user_id uuid NOT NULL UNIQUE REFERENCES users(id),
  name nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deletion_requested_at timestamptz
);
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
CREATE TABLE response_slots (
  project_id uuid NOT NULL REFERENCES projects(id),
  iso_weekday smallint NOT NULL CHECK (iso_weekday BETWEEN 1 AND 7),
  local_time time NOT NULL,
  PRIMARY KEY (project_id,iso_weekday,local_time),
  CHECK (extract(second FROM local_time)=0 AND local_time<'24:00'::time)
);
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
CREATE TABLE briefing_withdrawals (
  project_id uuid NOT NULL,
  briefing_id uuid PRIMARY KEY,
  actor_id uuid NOT NULL REFERENCES users(id),
  reason nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,briefing_id) REFERENCES briefings(project_id,id)
);
CREATE TABLE briefing_share_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  briefing_id uuid NOT NULL,
  actor_id uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,briefing_id) REFERENCES briefings(project_id,id)
);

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
CREATE TABLE request_attachments (
  project_id uuid NOT NULL,
  request_id uuid NOT NULL,
  asset_id uuid NOT NULL UNIQUE,
  PRIMARY KEY(request_id,asset_id),
  FOREIGN KEY(project_id,request_id) REFERENCES client_requests(project_id,id),
  FOREIGN KEY(project_id,asset_id) REFERENCES assets(project_id,id)
);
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
CREATE TABLE revision_ledger (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  decision_id uuid NOT NULL UNIQUE,
  delta smallint NOT NULL CHECK(delta IN (-1,0,1)),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,decision_id) REFERENCES scope_decisions(project_id,id)
);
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
ALTER TABLE assets ADD CONSTRAINT fk_asset_review FOREIGN KEY(project_id,review_id) REFERENCES review_versions(project_id,id);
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
CREATE TABLE signoff_notes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL,
  signoff_id uuid NOT NULL,
  owner_id uuid NOT NULL REFERENCES users(id),
  reason nonempty_text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(project_id,signoff_id) REFERENCES signoffs(project_id,id)
);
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
CREATE TABLE otp_mail_secrets (
  challenge_id uuid PRIMARY KEY REFERENCES otp_challenges(id),
  encrypted_code bytea NOT NULL,
  kms_key_version text NOT NULL,
  expires_at timestamptz NOT NULL
);
CREATE TABLE ai_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  job_id uuid NOT NULL REFERENCES jobs(id),
  attempt smallint NOT NULL CHECK(attempt BETWEEN 1 AND 2),
  pipeline text NOT NULL CHECK(pipeline IN ('BRIEFING','INTAKE','TRIAGE')),
  provider text NOT NULL, model text NOT NULL, prompt_version text NOT NULL,
  status text NOT NULL CHECK(status IN ('RESERVED','SUCCEEDED','FAILED','UNKNOWN')),
  input_tokens integer CHECK(input_tokens>=0),
  output_tokens integer CHECK(output_tokens>=0),
  reserved_cost_microusd bigint NOT NULL CHECK(reserved_cost_microusd>=0),
  actual_cost_microusd bigint CHECK(actual_cost_microusd>=0),
  usage_month_kst date NOT NULL CHECK(extract(day FROM usage_month_kst)=1),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(job_id,attempt)
);
CREATE INDEX ix_ai_usage ON ai_runs(project_id,usage_month_kst,status);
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
CREATE TABLE product_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id),
  event_type text NOT NULL,
  event_key text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(project_id,event_type,event_key)
);

-- 가변 데이터 갱신 시각. 애플리케이션의 row_version 증가는 별도 강제.
CREATE FUNCTION touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at := clock_timestamp(); RETURN NEW; END $$;
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['workspaces','github_installations','projects','milestones','github_items',
    'briefings','client_requests','request_items','issue_operations','pdf_artifacts','jobs'] LOOP
    EXECUTE format('CREATE TRIGGER touch_updated_at BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION touch_updated_at()',t);
  END LOOP;
END $$;

-- 앱 DB role은 테이블 owner/슈퍼유저가 아니다. qb_retention과 qb_cleanup은 별도 NOLOGIN role.
-- qb_retention은 승인된 파기 전용 계정에만, qb_cleanup은 첨부 정리 worker 계정에만 부여.
-- 일반 앱/워커에는 membership 금지. role 생성 및 GRANT는 별도 인프라 마이그레이션으로 실행.
-- 테스트 DB 포함 Alembic 업그레이드 전에 두 role을 사전 생성한다.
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
CREATE TRIGGER protect_review BEFORE UPDATE OR DELETE ON review_versions FOR EACH ROW EXECUTE FUNCTION protect_review_version();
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
CREATE TRIGGER protect_baseline BEFORE UPDATE OR DELETE ON baselines FOR EACH ROW EXECUTE FUNCTION protect_frozen_record();
CREATE TRIGGER protect_briefing BEFORE UPDATE OR DELETE ON briefings FOR EACH ROW EXECUTE FUNCTION protect_frozen_record();
CREATE TRIGGER protect_pdf BEFORE UPDATE OR DELETE ON pdf_artifacts FOR EACH ROW EXECUTE FUNCTION protect_frozen_record();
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
CREATE TRIGGER protect_ready_asset BEFORE UPDATE OR DELETE ON assets FOR EACH ROW EXECUTE FUNCTION protect_ready_asset_record();
-- 일반 앱은 READY 삭제 불가. 첨부 정리 worker(qb_cleanup)는 TTL 및 도메인 미참조 확인 후
-- READY ATTACHMENT만 삭제 가능. SIGNATURE/PDF READY 파일 및 증빙 파기는 qb_retention 전용.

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
CREATE TRIGGER protect_baseline_items BEFORE INSERT OR UPDATE OR DELETE ON baseline_items FOR EACH ROW EXECUTE FUNCTION protect_frozen_child();
CREATE TRIGGER protect_briefing_sources BEFORE INSERT OR UPDATE OR DELETE ON briefing_sources FOR EACH ROW EXECUTE FUNCTION protect_frozen_child();
CREATE FUNCTION protect_submitted_request() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.submitted_at IS NOT NULL AND
      (NEW.raw_message,NEW.answer,NEW.intake_questions,NEW.submitted_at,NEW.project_id,NEW.source,NEW.requester_name)
      IS DISTINCT FROM
      (OLD.raw_message,OLD.answer,OLD.intake_questions,OLD.submitted_at,OLD.project_id,OLD.source,OLD.requester_name)
  THEN RAISE EXCEPTION 'submitted request content is frozen'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER protect_request_content BEFORE UPDATE ON client_requests FOR EACH ROW EXECUTE FUNCTION protect_submitted_request();
```

### 6.3 트랜잭션·권한 필수 규약 (DDL 외 제약)

DDL의 FK/unique/check만으로 모든 정책이 성립하는 것은 아니다. 다음을 service layer 및 integration test에서 강제한다. 앱 역할에 TRUNCATE/DDL/role 변경 권한 금지, 불변 테이블은 INSERT/SELECT만 GRANT. `qb_retention`·`qb_cleanup` 사전 생성 및 보존/첨부 정리 프로세스 검증. `qb_cleanup`에는 첨부 정리용 권한만 부여하고 증빙 삭제권을 부여하지 않는다. 테스트 DB 준비 시 Alembic 업그레이드 전 NOLOGIN role 생성, role 부재 오류와 불변 예외를 구분해 테스트한다. SQLAlchemy 모든 변경 경로는 동일 서비스 사용. RLS는 추가 방어층 권장: MVP는 복합 FK+스코프 repository+DB role 분리+교차 테넌트 테스트 필수; RLS 미구현 시 이를 DB 수준 전체 조회 격리라고 주장하지 않는다.

| TX | 락 / 트랜잭션 규칙 | 적용 |
|---|---|---|
| TX01 | workspace row → project row → domain row 순서. owner·installation·repo·status 재검증; 활성화와 baseline 확정·token 발행 원자 처리 | 프로젝트 생성/활성화·연동 |
| TX02 | project lock, 이전 token 폐기·session/OTP revoke, 새 암호문/hash insert. 유효한 token이 하나만 남음 | 링크 회전/폐기 |
| TX03 | project lock; 현재 확정 baseline supersede→새 CONFIRMED; child는 DRAFT에서만 변경; Issue kind만 선택, 근거/공개 여부 검증, 수정 원장 합계 <= 새 한도 | 계약 기준선 확정 |
| TX04 | project lock; 슬롯 최대 14, (요일, 시각) 중복 거부; briefing_days 중복 거부(조용한 정렬·중복 제거 금지); 휴무 기간과 다음 확인 시각 계산은 §5.2; 집중 세션 활성 여부 확인 및 이전 종료 | 집중 설정 |
| TX05 | project lock→briefing row; 일반 브리핑 period monotonic, 열린 초안 제약(수동/정정 생성 409), source/current visibility, event_id와 item/version 일치 및 expected revision 검증; frozen 내용 생성, 일반/수동 발행 watermark 전진·정정 watermark 불변 | 브리핑 |
| TX06 | project lock→request row; portal grant/session 및 첨부 uploader/종류/READY/최대 3 검사. INTAKING에서만 답변/첨부 변경, 제출 후 attachment insert/update/delete 금지(보존 파기 제외), AI 결과 조건부 반영 | 접수·분석 |
| TX07 | project lock→request_item; 판정 baseline이 현재 확정인지, 근거 ID가 해당 기준선에 있는지 검증. 결정과 ledger delta=새 units−직전 units 함께 저장, 0<=SUM<=한도, 다른 프로젝트 item 참조 거부. 확정 항목 삭제 금지 | 판정·회신 |
| TX08 | project lock→item→operation; 최신 판정·연결 검증, 외부 호출은 commit 후. lease fencing, UNKNOWN 재대사. 작업 중인 항목 판정 정정/종료 금지 | Issue 등록 |
| TX09 | project lock→milestone→review; version 증가·이전 READY 철회(`review_events.owner_id`=새 검수 요청 Owner, `reason`="새 검수 버전 요청으로 자동 철회")·OTP revoke, 공개 항목/현재 기준선/이메일 검증, 마일스톤 고객용 제목·설명 및 등록된 동의 버전 전문 동결, canonical hash 작성 | 검수 요청 |
| TX10 | project lock→review→challenge; ACTIVE project/state/hash/인증 검증 및 정확한 attempts 차감(잘못된 OTP도 별도 commit); signature asset의 project/session/review/kind/digest 일치, 단일 승인 또는 반려 이벤트·PDF job insert; 승인 시각 한 번 생성. OTP가 틀리면 signoff 없음 | 검수 승인·반려 |
| TX11 | project lock→review→challenge; APPROVED 확인, 당시 이메일과 DOWNLOAD purpose, session 바인딩; download grant 발급. signoff→review와 challenge→review 일치 검증. 서명 asset은 uploader·review·kind 일치 | 증빙 조회 |
| TX12 | job lock+lease_token; domain version 검사; PDF READY asset 생성 후 signoff와 동일 scope 검증; READY artifact 보호; 재시도는 같은 template version; FAILED는 같은 행·generation, READY 무결성 사고 재생성만 새 generation | 파일/PDF |
| TX13 | workspace lock; AI 일/월 budget·요청 수·동시성 예약(§8.3 전역 advisory lock 선행); ai_runs job/project 일치, 실패/UNKNOWN 포함 비용 기록; 중복 호출 방지 | AI 원가 |
| TX14 | 프로젝트 종료 시 진행 중 접수·READY review·미확정 Issue operation·미처리 작업 확인, 정리 후 상태 전이. DRAFT 폐기는 DISCARDED 전이만 수행(물리 삭제 금지, completed_at NULL). 파일/증빙 법적 보존·정리와 충돌하지 않도록 project lock | 종료/삭제 |

모든 FK 경로·작성자·asset kind·JSON schema는 Pydantic과 service에서 검증. 일반 앱 role은 임의 project_id를 바인딩할 수 없도록 인증 컨텍스트에서 scope를 생성한다. `row_version`이 있는 엔티티는 milestones 포함 갱신 시 +1. `briefing_days` 중복은 서비스에서 거부(422/400). DDL 내 touch trigger와 불변 트리거는 실제 PostgreSQL에서 순서/권한 테스트 필수. 고객 제출·접수·OTP 발급 등 멱등 결과에 비밀 반환이 필요한 경우 암호화된 단기 결과를 보관하거나 최초 응답 유실 시 기존 session grant로 receipt 재발급(이전 receipt 폐기)한다. 멱등 레코드 24h, 승인 및 Issue operation의 도메인 고유 제약은 영구(보존 기간 내).

## 7. FastAPI REST API 계약

### 7.1 공통 규약

Base `/api/v1`. JSON UTF-8, UUID, 날짜/시각 출력은 RFC3339 ISO 8601 `+09:00`; 입력은 오프셋 필수(없으면 422, 임의 보정 금지), 다른 오프셋은 같은 시각으로 해석. DB `timestamptz`, 검수 스냅샷 JCS 및 PDF UTC 표기는 `Z` 유지. enum은 §4.3/§6과 동일. Pydantic v2 `extra='forbid'`, 문자열 길이/배열 수·URL scheme 검증. mutating 요청에는 `Idempotency-Key`(UUID), 인증 쿠키 기반 변경은 `X-CSRF-Token` 및 Origin 검사; OAuth callback/웹훅은 각 인증 방식. 신규 portal session exchange는 아직 CSRF 토큰이 없으므로 same-origin Origin 확인 및 JSON Content-Type을 강제한다. 신규 session 성립 후 CSRF를 반환하며 이후 mutation에 필수 적용한다. 인증 응답·포털 응답·signed URL은 no-store. 요청/응답 DTO는 ORM 직접 직렬화 금지. 반환 ID는 내부 식별자이며 권한 토큰 아님. list는 기본 20/최대 100, `(created_at,id)` 또는 명시된 정렬 기준의 opaque cursor; cursor scope에 서명. PATCH는 부분 변경, `expected_version` 및 경쟁 충돌 검증. 비동기 작업은 202 + `job_id` 또는 도메인 상태 조회 URL 반환. webhook은 200 ACK. PDF 생성은 승인 성공과 독립(201).

오류 표준(메시지는 한국어, 세부 내부 예외 미노출):

```json
{"error":{"code":"REVIEW_VERSION_CONFLICT","message":"검수 대상이 변경되었습니다. 다시 확인해 주세요.","request_id":"trace-id","retryable":false}}
```

| HTTP | 코드 예시 | 규약 |
|---|---|---|
| 400 | INVALID_INPUT / INVALID_OTP | 구체적 필드 오류, 비밀 값 반사 금지 |
| 401 | SESSION_REQUIRED / SESSION_EXPIRED | 개발자 로그인 또는 포털 링크 재진입 |
| 403 | FORBIDDEN / CSRF_INVALID / APPROVER_REQUIRED | 행위 권한 없음 |
| 404 | NOT_FOUND | 존재 여부·다른 테넌트 구분 금지 |
| 409 | VERSION_CONFLICT / STATE_CONFLICT / LIMIT_ACTIVE_PROJECT / IDEMPOTENCY_CONFLICT / ISSUE_UNKNOWN | 새로고침·조치 필요 |
| 410 | LINK_EXPIRED / INTAKE_EXPIRED | 유효한 권한에서 만료 확인 시; 익명 비밀 불일치는 동일 일반 오류 |
| 413/415 | FILE_TOO_LARGE / UNSUPPORTED_MEDIA | 업로드 제한 |
| 422 | VALIDATION_ERROR | Pydantic 필드 오류(입력 비밀 제거) |
| 429 | RATE_LIMITED / AI_BUDGET_EXCEEDED | Retry-After, 수동 접수·회신 fallback |
| 503 | PROVIDER_UNAVAILABLE | 수동 경로·재시도 안내 |

### 7.2 인증·워크스페이스·프로젝트 (Owner)

아래 표의 `P`는 `/app/projects/{pid}`, `W`는 `/app/workspaces/{wid}` (모두 base 뒤). `P` 하위는 workspace 소속을 서버가 조인 검증한다. Owner 한 명이므로 멤버/초대 API 없음. DISCARDED 프로젝트는 목록에서 제외하고 읽기 불가.

| Method / Path | 입력 / 동작 | 응답 |
|---|---|---|
| GET `/auth/github/login` | OAuth state 발급/리다이렉트 | 302 |
| GET `/auth/github/callback` | code,state; 계정/primary·verified 이메일 및 beta_allowlist 확인, 초기 workspace 생성(동시·중복 로그인은 UNIQUE(owner_user_id)로 기존 사용) | 303 + cookie |
| POST `/auth/logout` | 현재 dev session 폐기 | 204 |
| GET `/app/me` | 로그인·소유 workspace 목록, csrf, beta 한도 | 200 |
| GET/PATCH `W` | workspace name 조회/수정 | 200 |
| POST `W/github/install-intent` | 설치 state 및 이동 URL | 201 |
| GET `/auth/github/install/callback` | state/callback·user-installation 재검증 | 303 |
| GET `W/github/repos` | 검증된 설치 및 접근 가능 repo 목록 | 200 |
| POST `W/projects` | name,client_company_name,installation_row_id,github_repo_id; DRAFT 생성 및 초기 sync outbox | 201 + sync 상태 |
| GET `W/projects` | 상태 필터/페이지(DISCARDED 제외) | 200 |
| GET `P` | 설정(휴무 기간/공지 포함), 현재 baseline, 연결 상태/마지막 sync 및 stale 표시, 링크 prefix, unread count, row_version | 200 |
| PATCH `P` | name,client_company_name,briefing_days/hour(요일 중복 거부),staging_url,response_notice,away_starts_at,away_ends_at,expected_version | 200 |
| POST `P/activate` | 확정할 draft_baseline_id; 첫 확정·활성 한도 확인·token 발급 | 200 |
| POST `P/status` | action=PAUSE/RESUME/COMPLETE/ARCHIVE, expected_version | 200 |
| POST `P/discard` | DRAFT만 DISCARDED 전이, completed_at NULL, 물리 삭제 없음 | 200 |
| POST `P/github/sync` | 명시적 full sync 요청, 중복 실행 방지 | 202 |
| POST `P/github/reconnect` | 검증된 동일 installation/repo 복원, 재검증 작업 | 202 |
| GET `P/github/items` | kind,state,visibility, 페이지 | 200 |
| PATCH `P/github/items/{iid}` | client_title,client_visible,expected_version | 200 |
| GET `P/milestones` | GitHub 메타/고객 표시/검수 상태, row_version | 200 |
| PATCH `P/milestones/{mid}` | client_title,client_description,client_visible,dev_status,expected_version | 200 |
| GET/POST `P/baselines` | 목록/새 draft 생성(현재 확정본 복제 가능); 최초 DRAFT 생성 시 서버가 change_reason="최초 계약 기준선", revision_policy="" 설정, 확정 전 Owner 수정 가능 | 200/201 |
| GET/PATCH `P/baselines/{bid}` | draft의 summary,exclusions,revision_limit/policy,change_reason,items[] 전체 변경; 예상 revision(ETag) | 200 |
| POST `P/baselines/{bid}/confirm` | ACTIVE의 후속 기준선 확정; DRAFT 프로젝트 최초는 activate | 200 |
| POST `P/baselines/{bid}/discard` | DRAFT만 삭제(연결된 확정 기록 없음) | 204 |
| POST `P/portal-token/copy` | 현재 암호문 복호화, audit | 200 {url} |
| POST `P/portal-token/rotate` | §4.2, 새 url 반환 | 200 |
| POST `P/portal-token/revoke` | 토큰/세션/OTP 폐기 | 204 |
| GET `P/audit` | Owner용 마스킹 감사 이벤트 | 200 |
| POST `W/deletion-request` | 소유권 재확인 후 삭제 요청 기록(증빙 보존 예외 안내) | 202 |

### 7.3 집중·브리핑 (Owner)

| Method / Path | 입력 / 동작 | 응답 |
|---|---|---|
| GET/PUT `P/response-slots` | KST [{iso_weekday,time}], 0~14개, 중복 거부 | 200 |
| GET `P/focus` | 현재 활성 session 또는 null, next_check_at(§5.2 우선순위·휴무 기간·경과 표시 규칙) | 200 |
| POST `P/focus` | label,ends_at,next_reply_at | 201 |
| POST `P/focus/stop` | 조기 종료 | 204 |
| POST `P/briefings/generate-draft` | mode=scheduled/manual/regenerate, correction_of?; cutoff 서버 산출; 열린 초안이 있으면 수동·정정 생성 409 | 202 |
| GET `P/briefings` | 상태·페이지(철회 기록 포함) | 200 |
| GET/PATCH `P/briefings/{bid}` | draft title,body_md,share_text,staging_url_snapshot,expected_revision | 200 |
| POST `P/briefings/{bid}/publish` | expected_revision, 최종 공개 문구 확인; 일반/수동 발행 watermark 전진, 정정 불변 | 200 |
| POST `P/briefings/{bid}/discard` | DRAFT 폐기 | 204 |
| POST `P/briefings/{bid}/withdraw` | PUBLISHED 공개 철회 사유 | 200 |
| POST `P/briefings/{bid}/copy-share` | 발행 상태·철회 확인, 현재 포털 링크 삽입 | 200 {text} |
| POST `P/briefings/{bid}/mark-shared` | 수동 전송 확인 이벤트 | 201 |

수동 fallback: generate-draft는 AI 한도/장애 시 허용된 source 기반 빈 편집 가능한 draft를 반환/생성. Owner가 본문·공유 문구 작성 후 publish. 정정 브리핑 생성은 `correction_of` 선택 입력, watermark 불변. 수동 공지는 일반 기간 규칙을 적용한다. 초안 생성 상태는 job API로 확인.

### 7.4 요청·스코프·파일 (Owner)

| Method / Path | 입력 / 동작 | 응답 |
|---|---|---|
| GET `P/requests` | 상태/unseen/페이지, 내부 요약 | 200 |
| POST `P/requests` | source=OWNER_MANUAL,raw_message,requester_name?,asset_ids?; 접수·receipt 발급 | 201 |
| GET `P/requests/{rid}` | 원문·답변·AI 상태·하위 항목·공식 회신(읽기 표시 변경 없음) | 200 |
| POST `P/requests/{rid}/mark-seen` | 상세 확인 시 seen_at 설정 | 204 |
| POST `P/requests/{rid}/retry-analysis` | 미확정 항목만, 분석 실패/수동 재시도 | 202 |
| POST `P/requests/{rid}/rotate-receipt` | 기존 receipt 폐기, 새 조회 링크 1회 표시 및 audit | 200 |
| POST `P/requests/{rid}/items` | category,summary,milestone_id?,urgency,due_text | 201 |
| PATCH/DELETE `P/requests/{rid}/items/{iid}` | OPEN만 수정/삭제, expected_version | 200/204 |
| POST `P/requests/{rid}/items/{iid}/decisions` | baseline_id,verdict,reason,evidence_item_ids,revision_units,expected_version | 201 + ledger 잔여량 |
| POST `P/requests/{rid}/items/{iid}/messages` | decision_id,body; 명시 발행 | 201 |
| POST `P/requests/{rid}/items/{iid}/issue-operation` | decision_id,approved_title,approved_body | 202 또는 기존 결과 |
| GET `P/requests/{rid}/items/{iid}/issue-operation` | 상태/연결 정보 | 200 |
| POST `P/requests/{rid}/items/{iid}/issue-operation/reconcile` | UNKNOWN 대사 작업; 안전 확인 없는 retry 금지 | 202 |
| POST `P/requests/{rid}/items/{iid}/issue-operation/resolve` | 원격 Issue 번호 연결 또는 확인 근거 첨부 후 재시도; 서버 원격 검증 | 200/202 |
| POST `P/requests/{rid}/items/{iid}/close` | 최종 판정 필요, 작업 미완료 없음 | 200 |
| POST `P/requests/{rid}/close` | 모든 하위 CLOSED 검증 | 200 |
| POST `P/assets/attachments` | multipart, 검증 후 READY; 수동 접수용 | 201 |
| GET `P/assets/{aid}/download` | 연결된 첨부만, short URL | 200 |
| GET `P/jobs/{jid}` | scope 검증, 진행/오류 코드 | 200 |

`public_summary`는 접수 원문/답변의 고객용 구조화 결과(원문의 사실만)이며 개발자 내부 요약과 분리. Owner가 수정·확인한 공식 회신만 고객에게 발행. AI 결과에서 하위 항목의 내부 근거를 DTO로 직접 전달하지 않는다. 회신 발행은 동일 item의 최신 판정 참조; 과거 회신은 수정 없이 추가 기록. 첨부 다운로드는 Owner만. Issue 원격 대사에서 본문을 조회할 수 있는 예외는 operation marker 문자열 존재 여부 판정에 국한하고 본문 전체/다른 필드 저장·로그·LLM 전송 금지(§5.1 allowlist의 명시적 예외).

### 7.5 검수·증빙 (Owner)

| Method / Path | 입력 / 동작 | 응답 |
|---|---|---|
| POST `P/milestones/{mid}/reviews` | public_item_ids,checklist[],staging_url,build_id,approver_email,consent_version; 미등록 버전 422, 마일스톤 고객용 제목/설명 및 동의 전문 동결, 기존 READY 철회 | 201 {review_id,version,hash} |
| GET `P/milestones/{mid}/reviews` | 버전·상태·반려/철회 이력 | 200 |
| GET `P/reviews/{vid}` | frozen payload,승인자,상태,증빙 ID | 200 |
| POST `P/reviews/{vid}/withdraw` | 사유, expected_hash | 200 |
| GET `P/signoffs/{sid}` | 증빙 및 PDF status, 정정 기록 | 200 |
| POST `P/signoffs/{sid}/notes` | 정정 사유 append | 201 |
| POST `P/signoffs/{sid}/pdf/retry` | FAILED는 같은 행·generation 재시도, READY 무결성 사고 대응만 새 generation; 동일 template version | 202 |
| GET `P/signoffs/{sid}/pdf` | READY artifact short URL 및 hash | 200; pending/failed 409 |

### 7.6 Public portal (공용 세션 + 행위별 권한)

`Q` = `/portal/{public_id}`. 프로젝트 DB ID 대신 공개 ID로 조회. 아래 session exchange 외에는 유효한 portal session 필수. `R`는 해당 request receipt grant 추가, `O`는 지정 승인자 OTP, `D`는 해당 signoff 다운로드 grant. 공개 프로젝트 목록 없음. INTAKING 시작과 ACTIVE 쓰기 한도는 서버 검증. COMPLETED/ARCHIVED는 기존 요청/발행/증빙 조회만(다운로드 OTP는 허용), PAUSED에서도 조회/기존 증빙 다운로드 가능. READY 검수 버전은 유지하고 승인·반려·APPROVE OTP 발급은 409 `STATE_CONFLICT` 및 안내 문구로 거부; RESUME 후 진행.

| Method / Path | 권한 | 입력 / 동작 | 응답 |
|---|---|---|---|
| POST `Q/session/exchange` | token secret | body secret, UUID 공개 식별자 | 200 cookie + csrf |
| POST `Q/session/logout` | Visitor | 세션 폐기 | 204 |
| GET `Q` | Visitor | 공개 브랜딩, focus,next_check_at,response_notice(휴무 공지),progress,last_sync 및 stale 표시,공개 마일스톤/브리핑 요약 | 200 |
| GET `Q/briefings` | Visitor | PUBLISHED, 미철회만, 페이지 | 200 |
| GET `Q/briefings/{bid}` | Visitor | 공개 발행본만 | 200 |
| POST `Q/assets/attachments` | Visitor | multipart, 현재 session uploader 지정 | 201 {asset_id} |
| POST `Q/requests/intake` | Visitor | raw_message,requester_name?,asset_ids[] | 201 {rid,receipt_url,question_status} |
| POST `Q/requests/{rid}/claim` | Visitor+receipt secret | body secret, scope 일치; grant 저장 | 200 |
| GET `Q/requests/{rid}` | R | 접수 질문/고객 요약/공식 회신, 상태 | 200 |
| POST `Q/requests/{rid}/submit` | R | action=ANSWER/SKIP, answer? | 200 {status:SUBMITTED} |
| POST `Q/requests/{rid}/cancel` | R | INTAKING만 취소 | 204 |
| GET `Q/reviews/{vid}` | Visitor | 공개 동결 checklist, 동의 전문, build_id, hash, masked email | 200 |
| POST `Q/reviews/{vid}/signature` | Visitor | multipart PNG, session 바인딩; review READY 확인 | 201 {asset_id} |
| POST `Q/reviews/{vid}/otp` | Visitor | purpose=APPROVE/DOWNLOAD; 대상 이메일 서버 선택, 한도 확인; APPROVE는 ACTIVE만 | 202 {challenge_id,expires_at} |
| POST `Q/reviews/{vid}/approve` | O | version_hash,challenge_id,code,signer_name,title?,signature_method,signature_asset_id?,checked_item_ids[],agreed_checks[],typed_consent?; ACTIVE만 | 201 {signoff_id,pdf_status} |
| POST `Q/reviews/{vid}/reject` | O | version_hash,challenge_id,code,reason; ACTIVE만 | 200 {status:CHANGES_REQUESTED} |
| POST `Q/signoffs/{sid}/download-grant` | O(DOWNLOAD) | challenge_id,code | 200 {expires_at} |
| GET `Q/signoffs/{sid}` | D | 고객용 증빙 상태 및 정정 기록 | 200 |
| GET `Q/signoffs/{sid}/pdf` | D | READY artifact short URL+hash | 200 |

최초 승인 응답 직후 승인자 편의를 위해 APPROVE challenge의 성공을 기반으로 동일 세션에 10분 DOWNLOAD grant를 원자적 생성할 수 있다(같은 challenge 재소비 없이 별도 목적 grant; 이후 만료 시 DOWNLOAD OTP). `download_grants`의 challenge는 승인 challenge 또는 DOWNLOAD challenge 가능하며 §6.3 TX11에 이 예외를 적용. 새 DOWNLOAD grant 발급 시 기존 grant를 원자적으로 교체한다. 리뷰 화면의 공개 APPROVED 상태에서 PDF가 필요하면 해당 버전의 signoff_id만 제공; PDF/승인자 이름·이메일은 grant 전 미노출. OTP 이메일 요청은 마스킹 주소에 발송되며 임의 주소 입력 기능 없음.

### 7.7 웹훅 및 내부 운영

| Method / Path | 처리 | 응답 |
|---|---|---|
| POST `/webhooks/github` | raw body HMAC/이벤트·delivery 검증 → safe inbox 및 처리 job durable commit | 200, 잘못된 서명 401, 일시 DB 장애 503 |
| GET `/health/live` | process 상태, 내부 정보 미노출 | 200 |
| GET `/health/ready` | DB 등 필수 연결 점검, 내부 네트워크/인증 제한 | 200/503 |

Worker 재처리·보존·계정 승인·운영자 조치는 내부 CLI/관리된 job으로만(`beta_allowlist` 등록은 내부 CLI), 일반 공개 API 없음. 결제/webhook/toss 경로 없음.

### 7.8 공개/내부 DTO 예시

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

```json
{
  "request_id":"<uuid>","status":"RECEIVED","submitted_at":"2026-12-09T12:00:00+09:00",
  "summary":"관리자 다운로드 항목 확인 요청",
  "replies":[{"message_id":"<uuid>","body":"확인 후 별도 일정 협의를 안내드리겠습니다.","published_at":"2026-12-09T17:00:00+09:00"}]
}
```

공개 요청 status는 `DRAFT`(INTAKING), `RECEIVED`(SUBMITTED/TRIAGING/PENDING_REVIEW/ANALYSIS_FAILED, 공개 회신 없음), `REPLIED`(공개 회신 존재), `CLOSED`, `CANCELED`, `EXPIRED`. 내부 판정 진행 중/AI 실패는 노출 금지. Owner DTO는 원문·첨부·AI/최종 판정·근거·버전 및 Issue 상태 제공, secret/token 원문/OTP/저장소 서명 URL은 전용 엔드포인트에서만. Portal DTO 테스트는 허용 필드의 정확한 집합 및 비공개 sentinel 검사로 회귀 방지.

## 8. AI 파이프라인 및 안전·원가 제어

### 8.1 모델 정책 및 공통 계약

- Provider-agnostic `LLMService` interface: `generate(pipeline, sanitized_context, schema, limits, prompt_version) -> validated result | typed error`. 개발 중 LLM mock + 수동 모드 사용. 실제 공급자·키는 PoC 시점에 결정하며 후보 우선순위는 사용자가 지정. MVP 실제 공급자 1개, 저비용 텍스트 모델부터 한국어 평가 후 필요 시 같은 공급자 고추론 모델 선택. Claude/Gemini/OpenAI는 후보일 뿐 확정 모델·리전 없음. 공급자 계약, 데이터 보존/학습 설정, 전송 지역, 위탁/국외 이전 및 고객 NDA 검토를 통과할 때만 실사용 AI 활성화. 미통과 시 수동 모드로 기술 검증 가능하지만 AI MVP 출시 게이트 미통과.
- 입력: allowlisted 필드만; 이름·이메일·IP·URL secret·서명·첨부·키·인증정보 제외, 텍스트 내 민감정보 패턴/비밀 마스킹, 원문은 DB에 보존. 사용자/GitHub 문자열은 데이터로 escape/직렬화, 시스템 지시와 분리. XML/JSON 구분자만으로 보안 보장하지 않는다. 외부 도구 호출·브라우저·코드 실행·DB 조회 권한 없음. 클라이언트 파이프라인은 내부 제외조건/가격/계약/AI 판정 미전송. 공급자에 전송할 데이터 미리보기/처리 고지 제공, AI 비활성/수동 처리 경로 제공.
- 응답은 JSON schema + Pydantic strict + 의미 검사(허용 enum, 길이, 근거 ID 존재, 원문 기한/긴급도 보존, 금칙 및 비밀 패턴, URL/HTML 제거). Prompt injection·정책 위반 시 폐기 후 1회 재시도 또는 고정 질문/수동 처리. 단어 필터만으로 의미 수준 누출 방지를 보장하지 않으며 평가·사람 검토 병행. Intake의 실시간 고객 질문은 특히 자유 생성 출력의 위험이 있으므로 **승인된 질문 템플릿 ID + 공개 마일스톤 ID**를 모델이 선택, 서버가 문구 렌더링(자유 텍스트 직접 노출 금지).
- 3개 파이프라인 공통: 작업 ID, 모델/공급자, prompt 버전, baseline/source revision, latency, 토큰·예상/실제 비용, 오류 코드만 관측. 프롬프트/응답 전문을 운영 로그에 남기지 않는다. AI 결과 자체는 필요한 내부 DB 필드에 최소 저장. timeout/JSON 실패 포함 총 2회 호출; 응답 불명은 예상 최대 비용을 보수적으로 차감. 공급자 장애 시 자동으로 다른 공급자로 개인정보 전송 금지.

### 8.2 스키마 및 처리

| 파이프라인 | 입력 | 출력 스키마(추가 필드 거부) | 실패/승인 |
|---|---|---|---|
| BRIEFING | 공개 이슈 ID/고객 제목/관측 상태, 기간, Owner 공개 다음 계획 | `{title, summary_md, highlights:[{item_ids,text}], next_steps:[{item_ids,text}]}` | source ID/상태 검증, 임의 날짜·완료 금지. 빈 draft 수동 편집. Owner 승인 publish 및 별도 최종 공유문구 |
| INTAKE | 마스킹된 원문, 공개 milestone ID/고객명 | `{is_clear_enough, category, questions:[{template_id,milestone_id?}]}` (0~2) | 허용 ID만. 템플릿: '어느 기능에 해당하나요?', '기대하시는 동작이나 결과를 알려주세요.', '언제까지 필요한지 알려주세요.' 임의 가격/거절 문구 없음. 실패 시 고정 질문/skip |
| TRIAGE | 원문·답변, 확정 baseline ID/항목, 제외 규칙, 잔여 수정 횟수 | `{public_summary, items:[{category,summary,urgency,due_text,source_excerpt,milestone_id?,verdict,evidence_item_ids,reason,effort_hint?,reply_accept,reply_out_of_scope}]}` (1~10) | 모든 판단은 제안, 불명확/근거 부족이면 NEEDS_CLARIFICATION. effort_hint '추정/미확정' 표시. 실패 시 수동 하위 항목/회신 |

`source_excerpt`는 원문/답변에 존재하는 근거 부분(마스킹 후)만 허용. evidence_item_ids는 선택 baseline의 항목 ID만. 제목만으로 모호한 항목을 범위 외로 단정하지 않는다. 모델 confidence 숫자 대신 근거 부족 기본값. 감정 순화 결과는 고객용 `public_summary`와 내부 항목 `summary`로 정의하며 감정 점수 필드는 만들지 않는다. 고객용 public_summary는 원문 기반 안전 텍스트로 제한하고 검증 실패 시 원문 기반 기본 접수 상태만 반환. 고객 화면에서 AI 스코프 제안 절대 직접 발행하지 않는다. Markdown은 raw HTML 비활성, URL https만, script/onerror/javascript/data 및 외부 이미지 차단, 자동 링크 프리뷰 없음.

### 8.3 운영 한도 (초기 베타 정책)

| 대상 | 한도/정책 |
|---|---|
| Public GET | IP 60/min, project 300/min(신뢰 proxy만 IP 추출) |
| 접수·업로드 | IP 10/h, 프로젝트 30/h, workspace 50/day, project 동시 intake 5; 접수와 AI 제한 분리 |
| AI | workspace 30 호출/day, 300/month(KST), 프로젝트 동시 1, 입력 최대 8,000 tokens / 출력 최대 1,500; 모델 토크나이저로 계산. 계약 기준선이 잘릴 경우 명시적 검색/부분 근거 및 NEEDS_CLARIFICATION, 무음 절단 금지 |
| 비용 | workspace 월 5 USD 및 전체 베타 월 50 USD(초기 설정값, 실측 후 조정). 실제 모델 단가 구성 관리, `ai_runs` 원장에 microUSD 저장. 예상 최대비용을 호출 전 원자적으로 예약. 전체 베타 한도는 전역 advisory transaction lock, workspace lock과 순서 일관(전역→workspace) |
| 실패 차감 | 호출 전 예약 → 실제 사용량 정산, 실패/UNKNOWN은 실제 또는 예약 상한 보수 차감, provider 대사 후 정정. 로컬 검증 실패/캐시 결과는 외부 호출 미발생이면 미차감 |
| 첨부 | PNG/JPEG/WebP만(서명 PNG), 5MiB×3, 픽셀 최대 20MP, magic byte 확인·디코딩/재인코딩/EXIF 제거·스캔; SVG/PDF/압축 파일 금지. 프로젝트 총 첨부 저장량 100MiB(서명/PDF는 별도 용량). 개발 중 악성코드 스캔 인터페이스 우선, S6 출시 게이트 전 실제 스캔 구현 및 T16 검증 필수 |
| OTP | §4.2 프로젝트/이메일/IP 합산 및 시도 제한. 공급자 quota 별도 |

한도 초과는 메시지 접수 자체를 AI budget 때문에 막지 않는다(보안 rate limit 초과는 429). 비AI 접수/수동 브리핑·판정·회신 경로 제공. Redis 장애 시 공개 mutation·AI·OTP는 fail-closed/503, 읽기 API는 DB 권한 검증과 edge 제한 하에 제공 가능. 고정 3개 파이프라인의 한국어 평가셋: 50개 이상 injection, 정상 50개 이상(혼합 요청·범위 불명확·기한/긴급도·재오픈/미병합·민감 정보). 출시 목표: 내부 비밀/금지 문구 노출 0, 근거 ID 유효 100%, 핵심 요구·기한 보존 95% 이상(사람 평가), 확인되지 않은 배포/완료 진술 0, 구조화 실패 fallback 100%. 품질 점수는 실측 전 미확정, 데이터셋 버전/모델 버전 함께 기록.

## 9. 화면 및 UX 계약

### 9.1 정보 구조 및 주요 화면

```mermaid
flowchart LR
  L[GitHub 로그인] --> D[Owner 대시보드]
  D --> N[프로젝트 생성/연동]
  N --> B[공개 범위/기준선 확정]
  B --> H[프로젝트 홈/포털 공유]
  H --> F[집중 설정]
  H --> R[브리핑 스튜디오]
  H --> I[요청 인박스/항목 판정]
  H --> S[마일스톤/검수 버전]
  K[카톡 링크] --> P[무로그인 포털]
  P --> Q[요청 접수/질문 또는 건너뛰기]
  Q --> T[개별 조회 링크/회신]
  P --> V[검수 버전 확인]
  V --> O[지정 이메일 OTP/동의/서명]
  O --> Z[승인 완료/PDF 준비 중]
  Z --> X[PDF 다운로드]
```

| 화면 / 경로 | 대상 | API 매핑(§7) | 필수 UX 상태 |
|---|---|---|---|
| `/app` | Owner | me, W/projects | 활성 1개 제한, DRAFT/종료 프로젝트 분리, DISCARDED 목록 제외, 빈 상태 |
| `/app/projects/new` | Owner | install-intent,repos,create,sync,baselines,activate | 연결 권한 부족/조직 승인 대기, sync 진행, 기준선 확인(완료 사유 없음으로 닫힌 이슈 n건 경고), DRAFT 폐기, 공개 미리보기 |
| `/app/projects/{pid}` | Owner | P,token copy/rotate/revoke,focus,response-slots,status | 링크 복사/회전 확인, 미확인 수, 권한 상태와 오래된 sync 구분, 삭제된 원계약 항목 n건 안내, 휴무 기간/공지 설정, 읽기 전용 |
| `/app/projects/{pid}/briefings` | Owner | briefings/generate-draft,PATCH,publish,copy-share,mark-shared | 초안 생성 중/수동 fallback, 열린 초안이 있으면 발행 또는 폐기 안내, 공개 미리보기, 철회/정정, 미공유 |
| `/app/projects/{pid}/requests` | Owner | requests,mark-seen,items,decisions,messages,issue-operation | 원문 접힘(긴급도/기한은 노출), 항목 분리·근거·잔여 수정, 회신/Issue 독립, UNKNOWN 안내 |
| `/app/projects/{pid}/milestones` | Owner | milestones,reviews,signoffs,pdf/retry | 버전 동결, 반려/철회/승인 이력, PDF 실패 및 재시도 |
| `/app/settings` | Owner | workspace,logout,deletion-request | 개인정보 정책, 삭제/보존 안내, 결제 메뉴 없음 |
| `/p/{public_id}` | Visitor | session/exchange,Q,briefings | 링크 만료/재발급 요청 안내, focus 확인 예정/휴무 공지, progress null/동기화 stale 표시, 공개 피드 |
| `/p/{public_id}/request/new` | Visitor | assets,requests/intake,submit | 텍스트 필수/첨부 제한, 질문 대기/건너뛰기, 접수 완료, 조회 링크 보관 안내 |
| `/p/{public_id}/requests/{rid}` | Requester | claim,GET request | 조회권 없음/분실 안내, 공식 회신, 민감 정보 공유 경고 |
| `/p/{public_id}/reviews/{vid}` | Approver | review,otp,signature,approve/reject | 버전·배포 ID·동의, OTP 만료/오류, PAUSED 승인·반려 및 APPROVE OTP 불가 안내, 서명 또는 대체 동의, 재검수 안내 |
| `/p/{public_id}/signoffs/{sid}` | Approver | download-grant,signoff,pdf | 승인 완료와 PDF 준비 분리, 만료 시 재인증, 파일 오류 안내 |

### 9.2 디자인 토큰 (기존 브랜드 방향 유지)

| 토큰 | 값 | 용도 |
|---|---|---|
| `--bg-canvas` | #FAF9F7 | warm white 배경 |
| `--text-primary` | #16161A | 본문·제목 |
| `--surface-focus` | #121926 | 집중 배너/CTA |
| `--accent-calm` | #8E7CC3 | 보조 장식/포인트(작은 본문 대비 확인 후 사용) |
| `--bg-calm-soft` | #F2EFF9 | 집중/구조화 안내 |
| `--status-scope` | #B4690E | 내부 범위 확인 필요 표시 |
| `--status-verified` | #2E6F5E | 승인 완료 표시 |

Pretendard 한글, Newsreader/Instrument Serif 숫자·영문 보조, JetBrains Mono 기술 ID(Owner만). 폰트는 자체 호스팅 및 라이선스 확인. 280~420ms fade, 집중 상태 pulse는 `prefers-reduced-motion` 적용/정지; 색만으로 상태 표시 금지. WCAG 2.2 AA 대비 목표(일반 글자 4.5:1), 키보드 focus·모달 trap·스크린리더 이름/상태·모바일 44px 권장 타깃. 캔버스 서명 불가 시 동일 동의의 키보드 대체 방식. iOS/Android 카톡 인앱 브라우저, clipboard 실패 시 텍스트 선택, 파일 업로드·OTP 앱 전환 후 복귀·새로고침 상태 복구 필수. 제3자 폰트/분석/링크 프리뷰 금지.

### 9.3 고객 문구 원칙

- 집중: '현재 핵심 기능을 작업 중입니다. 남겨주신 요청은 오늘 17:00경부터 순차 확인할 예정입니다.' 답변 시각 보장 표현 금지.
- 요청: '정확한 전달을 위해 한 가지만 확인해 주세요.' 또는 '바로 전달하기'. AI가 비용·거절을 직접 판정하지 않는다.
- 검수: '이 검수 버전의 승인 기록이 저장되었습니다. PDF를 준비 중입니다.' '계약상 권한이 있는 담당자만 승인해 주세요.'
- 모든 오류는 원인과 가능한 조치를 안내; 'AI 실패'만 표시하고 접수 차단 금지. 개발자에는 원문 접근 가능, 고객에게는 내부 AI 분석 비노출.

## 10. 보안·개인정보·운영 요구사항

### 10.1 보안 체크리스트

| 위험 | MUST 통제 |
|---|---|
| IDOR/테넌트 교차 | §4 스코프 검사, composite FK, 테스트 계정 A/B 모든 endpoint, Worker scope |
| 링크 유출 | fragment exchange, secret hash+KMS, no-store/no-referrer, log redaction, 회전과 session revoke, 카톡 preview 검증 |
| CSRF/XSS | SameSite+Origin+CSRF, CSP `default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'`(필요한 로컬 자원 제한), HTML 금지/escape, URL scheme 검증 |
| 웹훅/외부 이벤트 | HMAC, delivery dedupe, 제한 body size(초기 2MiB), durable ACK, 실패 대사 |
| 저장소 | private ACL, encryption at rest, object version, 랜덤 key, size/magic byte/scan/reencode, 인증 후 짧은 URL, URL 로그 금지 |
| PDF SSRF/LFI | 네트워크 차단, 외부 URL fetch 금지, 고정 템플릿, 폰트/서명 허용, CPU/memory/timeout |
| 비밀 관리 | GitHub private key, OAuth secret, OTP pepper, KMS, DB, LLM/mail key 분리·rotation·최소 권한, repo/.env commit 금지 |
| 외부 AI | §8 데이터 최소화, 전송/보존 정책 확인, no tools, 제한·검증, 실패 수동 처리 |
| 개인 승인 | OTP 목적/대상/세션/버전 바인딩, 1회 사용, 비밀 비교 일정 시간, 속도 제한·감사 |
| 로그 | request_id,scope pseudonymous ID,error code,latency만; token·OTP·raw request·GitHub 응답 본문·signed URL·prompt 전문 제외; debug prod 금지 |

개인정보보호법(국외 이전 등) 및 전자서명법 관련 검토를 출시 전에 수행. 법률 자문 및 고객별 계약/NDA 확인 필요. 이메일 공급자·LLM·스토리지·오류 모니터링의 위탁/리전/보존/재위탁 목록 작성, 전송 근거 및 필요 고지/동의 검토. 고객 데이터를 모델 학습에 사용하지 않는 계약/설정을 확인한 공급자만 허용(상품별 정책 확인). 처리방침, 권리 요청/탈퇴/열람·정정·삭제 대응 담당자 및 절차, 침해 대응·통지 기준 확정. 전자서명 효력·신원·법적 대표권·외부 위변조 방지에 대한 보장 문구 금지.

### 10.2 데이터 분류 및 보존표 (초기 정책 제안, 법률/계약 검토 후 확정)

| 데이터 | 접근 | 제안 보존 / 삭제 |
|---|---|---|
| OAuth state/임시 token | 인증 서비스 | 10분/사용 후 삭제, verifier 암호화 |
| dev/portal session | 인증 서비스 | 만료/철회 후 7일 내 purge(의존 grant 정리); 증빙/asset/challenge FK 참조 세션은 비활성 최소 식별 행만 보존, 관련 증빙과 함께 파기 |
| OTP 코드 암호문 | mail worker | 발송 완료 또는 만료 즉시 삭제, 최장 10분; 작업 재시도는 삭제 전까지만 같은 challenge, 사용자 재발송은 새 challenge; challenge hash/시도 기록 30일, 승인/반려 FK 참조는 필요한 비밀 최소화 후 증빙 보존과 동일; download grant 만료 시 grant 및 비참조 challenge 정리 |
| 미완료 접수 및 첨부 | Owner/해당 receipt | INTAKING 24h 만료, 취소/만료 후 7일 내 삭제; 첨부 참조 해제 후 미참조 READY ATTACHMENT는 qb_cleanup 정리 worker가 삭제 |
| GitHub 캐시/계약·발행·요청 원문·첨부 | Owner 및 제한 공개 | 프로젝트 운영기간 + 종료 후 180일; 증빙 관련 참조는 해당 증빙 보존기간까지 최소 필요 데이터만 |
| 승인·검수 버전·서명·PDF·IP/UA | Owner/해당 승인자, IP/UA 내부만 | 종료 후 3년 제안, 법률/계약 검토 후 변경; 법적 보존/분쟁 hold 시 범위·기한 기록 |
| 작업/inbox/멱등 | 운영 | 미참조 성공 작업 및 수신함 30일/멱등 24h, 실패 해결 후 30일; ai_runs 비용 집계 1년(개인정보 최소), 참조 jobs는 1년간 최소 행 보존(payload 비움) |
| audit/log | 제한 운영자 | 보안 로그 90일, 증빙 관련 audit는 증빙 보존에 맞춤(민감 전문 없음) |
| 분석 이벤트 | Owner/운영 | 180일 후 익명 집계만 |
| 백업 | 제한 복구 계정 | DB PITR 7일, 일일 암호화 백업 30일, 객체 버전 30일(증빙 보존정책과 별개). 삭제 데이터는 백업 복구 후 파기 목록 재적용 |

삭제 요청/계정 탈퇴: 사용자 접근·토큰 즉시 철회, DB/객체 삭제 대상 목록·법적 보존 예외 검토, 요청자에게 범위·예정 정책 안내. 보존 중 증빙은 앱이 수정하지 않고 별도 보존 계정만 기간 만료 및 승인된 파기 수행. 참조 관계에 맞춰 download grants → PDF/signoff notes/signoffs → review events/challenges → review_versions → 자식 데이터 → project 순서 등 FK 역순 삭제; 보존 중 FK는 최소 참조 행 보존. 서명 asset이 review를 참조하므로 signoffs 및 PDF 참조 해제 후 review 연결 asset을 먼저 파기한다. ai_runs가 참조하는 jobs는 1년간 최소 행(payload 비움)으로 보존하며 미참조 성공 작업만 30일 후 삭제한다. 증빙 삭제 전 승인된 파기 기록을 별도 제한 감사 저장소에 남김. 파기와 legal hold 정책을 IaC/운영 runbook에 구현해야 출시 가능. 계정 비활성화와 물리 삭제를 구분. 보존 담당자 역할은 일반 앱/worker와 분리, 백업 파기 검증. 일상 미참조 READY ATTACHMENT 정리는 별도 `qb_cleanup` 정리 worker가 수행(§6.2); SIGNATURE/PDF 및 증빙 파기는 `qb_retention`만 수행. `qb_retention` 역할의 임의 UPDATE는 금지.

### 10.3 배포·관측·복구

- staging/prod 별도 DB/Redis/object bucket/LLM/mail/GitHub App key, 실제 고객 데이터 테스트 환경 복제 금지. CI: lint, typecheck, unit, integration(PG16/Redis), OpenAPI diff, migration test, e2e, secret scan, dependency/container scan. 배포는 확장→데이터 마이그레이션→호환 확인→축소. rollback/runbook 및 DB migration lock. Sentry 등 오류 수집에서 민감 payload scrub.
- 초기 SLO 목표(실측 후 확정): 비AI API p95 500ms(일반 조회), 가용성 99.5%/월, webhook durable ACK p95 2초, 정상 sync 지연 15분 이내, PDF 정상 생성 60초 이내 목표(비동기), OTP 발송 요청 30초 이내 목표(메일 전달 보장 아님). 장애로 초과 시 stale/pending/fallback 표기. 동시 portal 20, 5개 파일럿에서 부하 검증; 수치 보장 아님.
- 초기 복구 목표 RPO 1h/RTO 4h(관리형 DB PITR·스토리지 versioning·복원 테스트 전 보장 금지). DB·객체 일관성/파일 digest/백업 복원, token 및 증빙 조회 재검증, 삭제 대상 재파기. 운영자 경보: 5xx 5분 5% 이상, queue oldest > 10min, sync stale > 30min, OTP/PDF 실패율 급등, AI 80% 예산, webhook signature 오류 급증, storage 용량 80%, backup 실패. 알림에서 고객 원문·secret 제외. 긴급 장애 시 외부 AI/Issue 쓰기/검수 승인 기능을 서버에서 차단하고 열람·원문 접수를 가능한 범위에서 유지(데이터 정합성 우선).
- 외부 서비스 상태·계약 변경 대응: adapter interface, pinned API version/SDK, 테스트 계정, 공식 문서 변경 시 contract test. GitHub·메일·LLM·스토리지 API 실제 동작은 §11 Gate에서 검증.

## 11. 6주 목표 로드맵 및 출시 게이트

6주는 일정 목표이며 인력·PoC 결과에 따라 재산정. 첫 작업은 S1 기반(모노레포·DDL 마이그레이션·OAuth/세션·테넌트 격리 테스트)까지 진행하며 단계별 보고·승인 후 다음 단계로 진행. S6 출시 게이트 전 실제 악성코드 스캔 구현 및 T16 검증을 `work/ROADMAP.md` 필수 조건으로 등록한다. 유료 결제 작업을 포함하지 않는다. 보안/데이터 무결성은 일정 때문에 생략하지 않는다.

| 구간 | 범위 | 완료 조건 |
|---|---|---|
| Gate 0 | 71개 추적표, MVP 범위 및 보존/데이터 정책, GitHub 권한/이메일/LLM PoC 계획 | D01~10 개정 결정 검토; P0 MVP 항목 설계 리뷰; 가용 인력·비용 확인 |
| Week 1 | 기반 인프라, OAuth/session/테넌트, DDL migration, design system; private repo·OTP/LLM PoC | 실제 PG16 migration/rollback, 교차 테넌트 테스트, 외부 권한/데이터 정책 확인 |
| Week 2 | GitHub 연결/웹훅/대사, 프로젝트·포털 토큰·baseline·집중 | 신규 비공개/기준선 오염 방지, 회전/권한 해제/재오픈/누락 복구 E2E |
| Week 3 | 브리핑 scheduler/초안·공개율·발행·카톡 공유 | 기간 경계/중복/숨김/철회, 카톡 인앱 복사/링크 테스트 |
| Week 4 | 무로그인 요청·receipt·항목/수정 원장/회신/Issue 작업 | AI 장애 접수, 혼합 항목, 판정 원장, 원격 UNKNOWN 대사, 인젝션 테스트 |
| Week 5 | 버전 검수·OTP·서명·PDF·반려/재검수 | 경쟁 승인·만료·해시·PDF 실패/복구, 불변 DB/파일, 양측 다운로드 |
| Week 6 | 통합 QA·보안·복구·실제 악성코드 스캔 검증·무료 베타 준비 | 아래 MVP 출시 게이트 전부 통과 후 파일럿 5명 온보딩, KPI 측정 시작 |
| 베타 이후 | 최소 2주 실사용 검증 | 지표 평가/지원·원가 개선, v2 결제 진입 결정 |

### 11.1 필수 검증 시나리오

| TC | 검증 내용 및 기대 결과 |
|---|---|
| T01 | A Owner/portal/receipt/OTP로 B workspace/project/object 조회·변경 전부 거부; 복합 FK 교차 INSERT 실패, milestones expected_version 충돌 검증, API +09:00 출력·오프셋 없는 입력 422 |
| T02 | OAuth state 변조·재사용·다른 브라우저·CSRF·로그아웃 후 session 재사용 거부; primary·verified 이메일 없는 로그인 거부, beta 허용 대상 확인, 동시 로그인 workspace 1개, 이메일 계정 식별·병합 없음 |
| T03 | 토큰 로그·리퍼러·캐시·카톡 preview에 secret 없음; 동시 회전 이후 하나의 token, 이전 session/OTP mutation 거부; 만료/폐기/종료 정책 |
| T04 | GitHub 위조 installation_id·다른 repo·권한 부족 거부; private repo PR files API 권한 PoC, 수집/로그/LLM에 patch 없음; 두 번째 repo 연결 거부 |
| T05 | 웹훅 중복/역전/누락·worker crash·Redis wipe·429·설치 해제→복원, full sync tombstone/재오픈/완료 이유 정합성, inbox 처리 job lease 복구, 동기화 지연과 권한 STALE 구분·CONNECTED에서만 쓰기 |
| T06 | 초기 기준선 확정 후 신규 이슈 미포함; 확정 baseline/child update/delete 거부, 후속 version+사용량 유지, 최초 DRAFT 기본값, 동시 활성화 최대 1, DRAFT 폐기 후 조회·목록 제외 |
| T07 | 숨김/비공개 이슈 및 상위 마일스톤 정보가 공개 DTO/진척/AI 입력/브리핑에 없음; 0/재오픈/미병합/PR 중복/추가 합의 시 산식 일치, NULL 완료 사유 미완료 및 기준선 경고, 삭제된 원계약 항목 안내 |
| T08 | 집중 시작 경쟁/연장/종료/만료/지난 시각/휴무 기간·공지·슬롯 제외 및 next_check_at 우선순위, 슬롯/briefing_days 중복 거부; 집중 중 접수/미확인 수 보존 |
| T09 | 정기·수동 중복 job, 기간 경계/발행 지연/빈 기간/폐기/재생성, 열린 초안 수동·정정 생성 409, 수동 발행 watermark 전진·정정 불변; 카톡 문구 최종본 일치, 링크 회전, 철회 이후 미공개 |
| T10 | 질문 0~2개/skip/AI 장애/새로고침/중복 submit/만료·receipt 분실/다른 브라우저; 다른 사람 요청 열람 차단 |
| T11 | 혼합 요청 독립 항목/판정/근거/회신, AI 실패 수동 처리, 정정 원장 delta·잔여량 동시성 및 음수 방지 |
| T12 | Issue 동시 생성/성공 응답 유실/원격 UNKNOWN→대사, 자동 중복 생성 없음; 회신 독립/부분 실패 재시도 |
| T13 | 검수 화면 후 대상 변경/재요청, 이전 hash 거부; 배포 URL 내용 변화와 build_id/기록 구분; OTP 다른 이메일·만료·5회 실패·재사용·다른 session·다른 버전 거부, 작업 재시도/사용자 재발송 구분, PAUSED 승인·반려·APPROVE OTP 409 및 RESUME, 동의 버전 422·전문 동결 |
| T14 | 동시 승인/반려, S3 실패/DB rollback, 원본·hash·서명 digest 검증; 불변 payload/child UPDATE/DELETE 일반 앱 role 거부; 접근성 대체 동의 |
| T15 | PDF 렌더 오류/재시도/worker kill/duplicate job, 승인 상태 유지, 동일 snapshot·template, FAILED 같은 generation/READY 무결성 사고 새 generation, 긴 한글/페이지/서명 정상, file://·내부 IP·외부 URL 차단 |
| T16 | 파일 magic byte·대형 이미지·다른 project/uploader·공개 ACL 차단, 만료 URL/첨부·PDF 권한, staging orphan TTL 정리, 실제 악성코드 스캔, qb_cleanup 미참조 READY ATTACHMENT만 삭제·증빙 삭제 거부 |
| T17 | 한국어 AI 평가셋 §8.3; 비용 예약 경쟁/월 경계/UNKNOWN/한도 초과, 정상 수동 접수 유지, secret/개인정보 전송 검사 |
| T18 | Markdown XSS, CSP, 로그 민감정보, 신뢰 proxy, IP+project/workspace limit, NAT/다중 IP, OTP 폭주 및 Redis 장애 안전 처리 |
| T19 | 모바일 카톡 iOS/Android 링크·복사 fallback·OTP 앱 전환·서명, 키보드/스크린리더·감소 모션·상태 텍스트·빈/오류/로딩 |
| T20 | 실제 PG16 migration/rollback, restore DB+객체·보존/삭제/법적 hold·백업 재파기, 감사/보존/첨부 정리 role 사전 생성 및 권한 검증, ai_runs 참조 jobs 최소 행 1년 보존, 실패 작업 재처리, SLO 부하 측정 |
| T21 | 파일럿 5개 프로젝트의 실제 온보딩, 브리핑 발행·카톡 공유·접수·검수 완료, 수동 등록 fallback, KPI/AI 원가 기록 |

**MVP 출시 게이트**: T01~T20 필수 통과(실제 악성코드 스캔 구현 및 T16 검증 포함), 핵심 흐름 E2E 100%, 심각/높음 보안 결함·데이터 손실·교차 노출 0, 비밀 유출 0(테스트 범위), DDL 적용/rollback 및 복구 리허설, GitHub/OTP/LLM 공급자 실환경 또는 승인된 sandbox PoC, 처리방침·보존/삭제·NDA·메일/AI 처리 정책 확인, 운영 대응 담당자 지정. T21은 제한 파일럿 진입 후 측정하며 표본·실측으로 다음 릴리스 판단. 미통과 시 일반 베타 출시 보류; 제한된 테스트만. 결제 계약은 MVP 게이트가 아니다.

## 12. 후속 확장 설계 (구현하지 않음)

### 12.1 v2 — Toss 결제 및 구독 전용

기존 후보 요금(Free 0원/Pro 월 29,000원/Studio 월 79,000원 VAT 포함)은 사업 가설로 보존. v2는 Free/Pro 단일 Owner 중심 요금제 검증부터 진행하고 Studio/좌석은 v3. '무제한 AI' 확정 금지: v1 usage 기반 fair-use·토큰·요청 상한과 가격을 검증한다. v1 `workspace_id`와 usage 원장을 유지하며 결제 모듈/entitlement만 추가한다.

| 검수 대응 | v2 필수 설계·출시 조건 |
|---|---|
| BILL-01 | 사업자·Toss 자동결제 계약/심사, SDK v2 빌링 인증 테스트, 상용 MID/키 확보 후 결제 활성화 |
| BILL-02 | GitHub와 Toss webhook 처리 규격 분리. Toss 공식 문서의 이벤트별 실제 서명/검증 수단 확인(모든 이벤트가 같은 HMAC secret을 제공한다고 가정 금지), 서버 결제 조회/주문 대조, durable inbox 이후 HTTP 200 ACK |
| BILL-03 | 자동결제 성공 웹훅을 전제하지 않음. 승인 API 응답과 payment 조회 대사로 상태 확정, 타임아웃 UNKNOWN 처리, 취소/변경 이벤트 별도 |
| BILL-04 | subscription+period 고유 invoice, payment attempt 및 안정적인 orderId/idempotency key. 공급자 지원 범위/유효기간 확인, 응답 불명 대사 전 자동 재청구 금지 |
| BILL-05 | billing cycle KST/말일(1/31 등) 규칙, 업/다운그레이드 다음 주기, 실패 유예/재시도/해지·환불·취소·영수증 정책, 상태 머신 확정 |
| BILL-06 | entitlement/usage ledger, 원자적 한도 할당. 초과 프로젝트는 읽기 전용/증빙 접근 보존, 데이터 삭제로 벌칙 금지 |
| BILL-07 | 실제 사용량 기반 원가/마진 민감도 및 상한, 비용 경보/초과 정책, 사용자 고지. 가격 확정 후 공개 |
| BILL-08 | customerKey와 billing key 수명 분리, 기본 카드 unique, KMS envelope/nonce/key version, 카드 교체·폐기, 원문 키 로그/프론트 노출 금지 |

v2 후보 엔티티: `billing_customers`, `billing_keys`, `subscriptions`, `invoices`, `payment_attempts`, `payment_webhook_inbox`, `entitlements`. **v1 DDL에는 생성하지 않음**. workspace 단위 복합 FK, 금액 CHECK, 상태 머신, 청구 기간 unique, KMS key rotation, 테스트/실환경 분리. 요금제/결제 UI·API는 v2 PRD/DDL/OpenAPI 별도 검수 후 구현. Gate Paid: 계약·실결제·중복 청구·응답 유실 대사·카드 교체·말일·해지·실패·환불·고지·고객지원 검증 전 유료 기능 비활성.

### 12.2 v3 — 기능 후순위 백로그

| 기능 | 확장 방향 및 선행 검증 |
|---|---|
| 복수 Repository | project_repositories 및 repo ID 포함 외부 키/마일스톤 매핑; 기존 단일 repo row를 안전하게 이관, 번호 충돌·권한 검증 |
| GitHub Projects v2 | organization 권한·GraphQL·웹훅/보드 필드 매핑 PoC 후 구현 |
| 워크스페이스 다인/Studio | workspace_members와 역할/초대/해임/소유권, Owner 결제 권한, 좌석 원장 및 추가 12,000원 후보 가격 검증; v2 결제 상태와 연동 |
| 워크스페이스 전체 집중 모드 | workspace/project 우선순위·동시 세션 및 예외 규칙 |
| 이메일·푸시 Digest / 알림톡 | 알림 채널/수신 동의·템플릿 심사·스케줄·중복 발송 방지, 비용 검증 |
| 스크린샷 AI 분석 | 명시 opt-in, 이미지 개인정보·NDA·보존·비용·품질 검사 |
| 수동 진척 프로젝트 | GitHub 없이 계약 기준선/진척 정의 및 고객 검증 별도 설계 |
| 추가견적/Change order/계약 PDF | 합의 버전·변경 요청·견적 승인, 계약서 추출 검증과 보안, AI 최종 확정 금지 |
| 포트폴리오 변환 | 종료 프로젝트 공개 동의·NDA·익명화·별도 발행 |
| Linear/Notion | 각각 권한·양방향 충돌·외부 ID·동기화/삭제 모델 |
| 다중 승인/강화 전자서명 | 승인자 대표권, quorum, 독립 타임스탬프/서명 검증, 법률 검토 및 마이그레이션 |

## 13. 기존 검수 71건 대응 추적표

상태는 **설계 반영** 또는 **후속 이관**이지 구현 완료가 아니다. 구현 테스트는 §11에 명시. v2/v3 항목은 설계 경계/후속 검증 조건을 남기고 MVP 코드에서 제외한다.

| 검수 ID | 우선순위 | 검수 항목 | 릴리스 | 반영 위치 | 검증 | 반영 방식 |
|---|---|---|---|---|---|---|
| AUTH-01 | P0 | 테넌트 격리 규칙 부재 | MVP | §4.1, §6.2~3 | T01 | scope 조인 + 복합 FK + 권한 시험 |
| AUTH-02 | P0 | 개인별 요청 조회 불가능 | MVP | §4.2, §5.3, §7.6 | T10 | 요청별 receipt와 세션 grant; 공용 목록 제거 |
| AUTH-03 | P0 | 공용 링크만으로 검수 승인 | MVP | §4.2, §5.4 | T13~14 | 지정 이메일 OTP, 행위/버전/세션 바인딩 |
| AUTH-05 | P0 | URL 토큰의 유출 표면 | MVP | §4.2, §10.1 | T03, T18 | fragment 교환, 세션 철회, no-store·로그 제거 |
| GH-01 | P0 | 복수 저장소와 단일 저장소 DDL | MVP 제한 / v3 | §2.2, §5.1, §12.2 | T04, v3 복수 repo | 단일 repo 강제; 복수 repo v3 |
| GH-02 | P0 | GitHub Projects 연동 권한·모델 부재 | MVP 제한 / v3 | §2.2, §5.1, §12.2 | T04, v3 GraphQL PoC | Projects v2 제외, 권한·매핑은 v3 |
| GH-03 | P0 | Contents 미요청이 코드 접근 불가를 보장하지 않음 | MVP | §5.1, §7.4 | T04 | 권한과 수집 정책 구분, endpoint/field allowlist |
| GH-04 | P0 | GitHub App 설치 귀속 검증 부재 | MVP | §5.1, §7.2 | T04 | state, 사용자 권한, installation 귀속/재검증 |
| SCOPE-01 | P0 | 초기 계약 기준선 자동 오염 | MVP | §5.1, §6.2~3 | T06 | 기준선 버전 고정, 신규 이슈 기본 제외 |
| SCOPE-02 | P0 | 복합 요청 분리와 단일 판정 모델 | MVP | §5.3, §6.2, §7.4 | T11 | request_items, 결정·회신·Issue 연결 독립 |
| SIGN-01 | P0 | 승인 시점 스냅샷 경합 | MVP | §5.4, §6.2~3 | T13 | review_versions 발행 시 동결, version/hash 검증 |
| SIGN-02 | P0 | 불변 레코드가 DB로 강제되지 않음 | MVP | §5.4, §6.2, §10.2 | T14, T20 | 불변 trigger/권한, PDF 분리, 보존 파기 role |
| SIGN-03 | P0 | URL·해시만으로 당시 구현 내용 입증 불가 | MVP 반영 / v3 강화 | §5.4, §10.1, §12.2 | T13~14 | build ID, JCS/hash, 서명 digest; 독립 인증 v3 |
| AI-01 | P0 | XML 구분자만으로 프롬프트 인젝션 방어 불가 | MVP | §8.1~3 | T17 | 템플릿 출력, 격리·검증·fallback·도구 차단 |
| AI-02 | P0 | 외부 LLM 데이터 처리 정책 부재 | MVP | §8.1, §10.1 | T17, T20 | 공급자/위탁·국외 이전·보존 검토, PII 최소화 |
| BILL-01 | P0 | 실결제 상용 계약 선행 | v2 이관 | §12.1 | Gate Paid | 상용 계약·SDK/키 PoC |
| BILL-02 | P0 | Toss 웹훅 202 응답 규격 충돌 | v2 이관 | §12.1 | Gate Paid | Toss 이벤트별 검증·200 ACK |
| BILL-03 | P0 | 자동결제 성공 웹훅 의존 불가 | v2 이관 | §12.1 | Gate Paid | API 승인 응답 및 대사 |
| BILL-04 | P0 | 갱신 중복 청구 방지 부족 | v2 이관 | §12.1 | Gate Paid | 주기 고유 invoice·UNKNOWN 재청구 금지 |
| DATA-01 | P0 | 교차 프로젝트/워크스페이스 FK | MVP | §4.1, §6.2~3 | T01 | 복합 FK, 서비스 scope, Worker 검증 |
| AUTH-04 | P1 | 해시 저장과 기존 링크 복사 충돌 | MVP | §4.2, §7.2 | T03 | 해시 검증 및 KMS 암호문으로 재복사, 감사 |
| AUTH-06 | P1 | IP 단독 제한과 공개 AI 남용 | MVP | §8.3, §10.1 | T17~18 | 다축 제한, 크기·동시성·비용 한도 |
| AUTH-07 | P1 | OAuth 및 쿠키 수명·CSRF 미정 | MVP | §4.2, §7.2 | T02 | OAuth state/PKCE, 검증 이메일, opaque 세션/CSRF |
| AUTH-08 | P1 | Studio 역할과 초대 관리 부족 | MVP 제한 / v3 | §2.2, §4.1, §12.2 | v3 역할별 E2E | 단일 Owner로 MVP 제한; 역할·초대·좌석은 v3 |
| AUTH-09 | P1 | 토큰 수명·회전 동시성 | MVP | §4.2, §6.3 TX02 | T03 | 90일 만료, 회전 락·세션 철회·종료 정책 |
| GH-05 | P1 | 웹훅 유실 및 재처리 | MVP | §3.3, §5.1 | T05 | durable inbox/dedupe, 재동기화, 실패 재전송 |
| GH-06 | P1 | 상태 동기화의 전체 수명주기 | MVP | §5.1, §4.3 | T05 | 이벤트/상태/커서·권한 해제 및 stale 표시 |
| GH-07 | P1 | 진행 중 항목과 완료만 수집 충돌 | MVP | §5.1~2 | T07, T09 | 진행/완료/계획 분리, 관측 이벤트·기간 집계 |
| GH-08 | P1 | Issue와 PR 중복·완료 정의 | MVP | §5.1~2 | T07 | Issue 중심, PR 보조, closed reason 구분 |
| GH-09 | P1 | 숨김 항목의 전파 범위 | MVP | §5.1~2, §7.8 | T07 | 기본 비공개, 공개 파생 필터·발행 검토 |
| GH-10 | P1 | 레포 없는 프로젝트/수동 진척 | MVP 제한 / v3 | §2.2, §5.1, §12.2 | T04 | GitHub 필수, 수동 진척 프로젝트 v3 |
| SCOPE-03 | P1 | TRIAGING 상태 및 ai_analysis_json 불일치 | MVP | §4.3, §5.3, §6.2 | T10~11 | 공통 상태 전이 및 실패/수동 처리 |
| SCOPE-04 | P1 | 바로 전달/질문 건너뛰기 | MVP | §5.3, §7.6 | T10 | 1라운드/skip/만료/중복 방지 |
| SCOPE-05 | P1 | 수정 횟수 사용 규칙 부재 | MVP | §5.3, §6.3 TX07 | T11 | 원장 delta 및 동시성, 취소 정정, 계약 정책 |
| SCOPE-06 | P1 | 회신과 Issue 생성 상태 혼재 | MVP | §5.3, §7.4 | T12 | 처리·회신·Issue 작업 분리, 부분 실패 복구 |
| SCOPE-07 | P1 | GitHub Issue 중복 생성 | MVP | §5.3, §7.4 | T12 | operation key, 원격 marker 대사, UNKNOWN |
| SCOPE-08 | P1 | 다회 회신 및 추가 협의 모델 | MVP | §5.3, §6.2 | T11 | 공식 회신 append-only, 고객 추가 의견은 새 접수 |
| FOCUS-01 | P1 | 워크스페이스 전체 집중 모드 미지원 | MVP 제한 / v3 | §2.2, §5.2, §12.2 | T08 | 프로젝트 단위만; workspace 전체 v3 |
| FOCUS-02 | P1 | 응답 슬롯 및 Digest Queue 미구현 | MVP 제한 / v3 | §5.2, §12.2 | T08 | 응답 슬롯·인박스 배지; 이메일/푸시 Digest v3 |
| FOCUS-03 | P1 | 집중 세션 중복·종료 규칙 | MVP | §5.2, §6.3 TX04 | T08 | 행 락, 세션 종료/교체, 현재시각 기반 |
| BRIEF-01 | P1 | 브리핑 기간 경계 및 중복 생성 | MVP | §5.2, §6.3 TX05 | T09 | watermark, 고유 작업키, 열린 draft, 빈 기간 |
| BRIEF-02 | P1 | 발행 콘텐츠와 카톡 문구 불일치 | MVP | §5.2, §7.3 | T09 | 최종 공유문구·링크, 발행 불변/정정 |
| BRIEF-03 | P1 | 전체 진행률 계산식 없음 | MVP | §5.1 | T07 | 최초 공개 계약 Issue 완료율, N=0 null |
| SIGN-04 | P1 | 이메일 또는 소속/직급 vs NOT NULL | MVP | §4.2, §5.4, §7.6 | T13 | 지정 이메일 필수/직급 선택, 검증 이메일 일치 |
| SIGN-05 | P1 | 반려 및 재검수 흐름 없음 | MVP | §4.3, §5.4 | T13~14 | 반려·철회·신규 버전, 원본 및 정정 이력 |
| SIGN-06 | P1 | PDF 백그라운드 vs 즉시 반환 | MVP | §5.4, §7.5~6 | T15 | 비동기 PDF 상태·재시도, 승인 유지 |
| SIGN-07 | P1 | 승인 및 서명 저장 원자성 | MVP | §5.4, §6.3 TX10 | T14 | 락/OTP consume/승인+outbox 원자, 파일 orphan 정리 |
| SIGN-08 | P1 | 개발자 PDF 조회 경로 누락 | MVP | §5.4, §7.5~6 | T15~16 | Owner 및 승인자 인가 PDF 조회, 짧은 URL |
| AI-03 | P1 | AI 판정의 근거와 과신 | MVP | §5.3, §8.2 | T11, T17 | 근거 ID·기준선·불명확 기본값, 개발자 확정 |
| AI-04 | P1 | 스크린샷 처리 범위 불명확 | MVP 제한 / v3 | §2.2, §8.3, §12.2 | T16~17 | 첨부 개발자 열람, 텍스트 전용; 이미지 AI v3 |
| AI-05 | P1 | LLM 실패·비용·버전 관리 | MVP | §3.3, §5.3, §8 | T10, T17 | 원문 먼저 저장, 호출 상한, 실패 fallback/버전·원가 |
| AI-06 | P1 | 감정 순화·요약 품질과 출처 | MVP | §8.2~3 | T17 | 원문 근거·긴급도/기한 보존, 한국어 평가셋 |
| AI-07 | P1 | LLM Markdown 및 사용자 입력 렌더링 | MVP | §8.2, §10.1 | T18 | Markdown HTML/외부 이미지 금지, CSP |
| BILL-05 | P1 | 플랜 변경·실패·해지 정책 | v2 이관 | §12.1 | Gate Paid | 주기/변경/실패/해지/환불 정책 |
| BILL-06 | P1 | 플랜 한도와 초과 데이터 처리 | v2 이관 | §12.1 | Gate Paid | entitlement·원자 할당·읽기 전용 |
| BILL-07 | P1 | 유료 AI 무제한과 고정 구독료 | v2 이관 | §12.1 | Gate Paid | 사용량 기반 가격/비용 상한 |
| BILL-08 | P1 | 카드 교체 및 billing key 관리 | v2 이관 | §12.1 | Gate Paid | 카드 수명·암호화·교체/폐기 |
| DATA-02 | P1 | 첨부·서명·PDF 저장소 보안 | MVP | §3.3, §8.3, §10.1 | T16 | private storage·파일 검증·TTL·인가 URL |
| DATA-03 | P1 | PDF 렌더러 외부 자원 접근 | MVP | §5.4, §10.1 | T15 | 격리 PDF·고정 템플릿·한글 폰트 |
| DATA-04 | P1 | 개인정보 보존·삭제·탈퇴 정책 | MVP | §10.1~2 | T20 | 데이터 분류/보존·파기·권리 요청·법적 hold |
| DATA-05 | P1 | 작업 큐 유실 및 DB/Redis 이중 쓰기 | MVP | §3.3, §6.2 | T05, T15, T20 | DB inbox/outbox, lease·재시도·DLQ |
| DATA-06 | P1 | 운영 인프라·복구 계획 | MVP | §10.3, §11 | T20 | 환경 분리·백업/복구·SLO·경보·runbook |
| UX-01 | P1 | 핵심 CRUD 및 화면 경로 누락 | MVP | §7, §9.1 | T19, E2E | API·권한·화면/오류·pagination·OpenAPI |
| UX-02 | P1 | 예정 회신 시각의 약속 표현 | MVP | §5.2, §9.3 | T08, T19 | 확인 예정 표현, 경과/연장/휴일 처리 |
| MVP-01 | P1 | 핵심 가설과 검증 지표 부재 | MVP | §2.4, §11 | T21 | 5개 파일럿/기초값·KPI·원가 |
| MVP-02 | P1 | 6주 일정과 범위 과밀 | MVP | §2, §11~12 | Gate 0, MVP Gate | 4개 운영 루프, 단일 repo/Owner, 결제 v2·기능 v3 |
| SCOPE-09 | P2 | 추가 견적 확정 흐름 부재 | MVP 제한 / v3 | §5.3, §12.2 | T11, v3 change order | MVP 협의 안내까지만; 견적/합의 자동화 v3 |
| BRIEF-04 | P2 | 수동 카톡 공유의 실제 운영 | MVP | §5.2, §9.2 | T09, T19 | 수동 공유 기록·카톡 clipboard fallback |
| DATA-07 | P2 | DDL 도메인 제약·갱신 시각 | MVP | §6.2~3 | T06, T11, T20 | CHECK/unique/FK/trigger/JSON validation |
| UX-03 | P2 | 모바일·접근성·서명 UX | MVP | §9.2, §5.4 | T19 | 모바일·접근성·대체 동의 |
| MVP-03 | P2 | 고객의 카톡 습관 전환 검증 부족 | MVP | §2.4, §5.3, §9 | T19, T21 | 카톡→포털 검증 및 Owner 수동 접수 |


## 14. 참고 자료 및 미확정 사항

### 14.1 근거 자료

- 1차 원문: `saas_prd_and_architecture.md` §1~9.
- 1차 검수: `QuietBridge_1차_설계_검수.xlsx` 상세 검수 71건(P0 20, P1 46, P2 5), 설계 결정사항 D01~D10, MVP 수정 로드맵.
- 갱신 근거: `PRD_REVIEW_V2.md` C절 권장안 및 B절 구현메모. 종결 항목과 선택되지 않은 대안은 반영하지 않는다.
- GitHub 공식 문서: [설치 인증](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation), [사용자 토큰](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app), [설치 REST API](https://docs.github.com/en/rest/apps/installations), [PR API 및 files 권한](https://docs.github.com/ko/rest/pulls/pulls), [웹훅 이벤트](https://docs.github.com/ko/webhooks/webhook-events-and-payloads), [실패 delivery 재전송](https://docs.github.com/en/webhooks/using-webhooks/automatically-redelivering-failed-deliveries-for-a-github-app-webhook). 설치 인증·사용자 권한·빌링 연동 문서는 개정 시 추가 조회했고, 나머지는 기존 검수 출처를 유지. 실제 API 계약은 PoC에서 확정한다.
- v2 Toss 참고: [자동결제 연동](https://docs.tosspayments.com/guides/v2/billing/integration), [웹훅](https://docs.tosspayments.com/guides/v2/webhook), [이벤트](https://docs.tosspayments.com/reference/using-api/webhook-events), [보안 체크리스트](https://docs.tosspayments.com/reference/using-api/security-checklist).
- 법률 참고(전문 검토 대체 아님): [전자서명법](https://www.law.go.kr/법령/전자서명법), [개인정보 보호법](https://www.law.go.kr/법령/개인정보보호법).
- 해시 정규화: RFC 8785 JSON Canonicalization Scheme, 구현 라이브러리 및 test vector는 PoC에서 선정.

### 14.2 실제 구현 전에 확인할 사항

1. 개발 인원·가용 시간·인프라 예산 및 이메일 발송 공급자 선정; 6주 목표 재산정.
2. private repo GitHub App 설치·재연동·최소 권한·원격 Issue 대사, 카톡 인앱 fragment 링크 교환 실제 검증.
3. LLM 공급자/모델·데이터 처리 계약 및 리전·보존 설정, 비용/한국어 품질 평가와 한도 확정.
4. 지정 이메일 검수 정책 및 개인정보/전자서명·보존기간·처리방침의 법률/계약 검토.
5. PG16 실제 마이그레이션, 애플리케이션 트랜잭션·권한·부하·복구·침투 테스트. 이 문서의 정적 검토를 실행 검증으로 오인하지 않는다.
6. 사용자가 지정하지 않은 초기 정책(활성 프로젝트 1개, 단일 Owner, 토큰·OTP 수명, AI 예산, 보존기간, 성능/KPI 목표 등)은 검수 기반 제안값이다. 변경 시 관련 PRD·DDL·API·테스트를 동시에 개정한다.

**다음 개발 산출물:** §6 기준 Alembic migration 및 실제 PG16 제약 테스트, §7 OpenAPI 3.1 명세와 생성 DTO, §11 테스트 스켈레톤. 위 범위 이외 신규 기능이나 v2/v3 코드 스캐폴딩은 MVP에 포함하지 않는다.
