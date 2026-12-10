# AI 파이프라인·안전·원가 제어 (70_ai_pipeline)

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §0 D07(L25), §2.2 AI 행(L73), §8.1(L1309~L1314), §8.2(L1316~L1324), §8.3 평가셋·출시 목표·한도 초과 처리(L1332~L1334 참조, L1338), §6.2 `ai_runs` DDL(L935~L951), §6.3 TX13(L1120), §10.1 외부 AI 행(L1412), §10.2 ai_runs 보존(L1428), §11.1 T17(L1477)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 범위·용어

### 1.1 다루는 범위
- 모델 정책과 공급자 승인 게이트, provider-agnostic `LLMService` 인터페이스 (PRD §8.1 L1311).
- 입력 계약(allowlist·마스킹·escape·도구 없음)과 출력 계약(schema·strict·의미 검사·fallback) (L1312~L1313).
- 3개 파이프라인 BRIEFING / INTAKE / TRIAGE의 입력·출력 스키마와 실패 처리 (L1318~L1324).
- 관측 항목·로그 금지 범위 (L1314).
- AI 비용 예약·정산 원장 `ai_runs`와 TX13 적용 (L935~L951, L1120, L1333~L1334).
- 한국어 평가셋과 출시 목표 (L1338).

### 1.2 모듈 경계(다른 문서 소유 — 참조만)
- AI 호출 수·토큰·비용 한도 수치, Redis 장애 시 AI fail-closed → `docs/00_common.md` §7 (PRD §8.3 L1332~L1338)
- 브리핑 초안 생성·발행 흐름(AI 호출은 source 고정 commit 이후) → `docs/30_focus_briefing.md` (L252~L253)
- 요청 접수 질문 라운드·분석 상태 전이·수동 항목 → `docs/40_request_scope.md` §2·§3 (L283~L284)
- 작업 원장 `jobs`, lease, 일반 재시도 규약 → `docs/60_files_jobs_webhook.md` §2·§3
- TX13 원문 → `docs/02_db_core.md` §6
- Markdown 렌더링·CSP 등 XSS 통제 전반 → `docs/90_security_privacy_ops.md` (L1407)
- 고객 문구 원칙('AI 실패'만 표시, 접수 차단 금지) → `docs/80_ui_common.md` §3 (L1397)

### 1.3 용어
| 용어 | 정의 | 근거 |
|---|---|---|
| 파이프라인 | `BRIEFING`, `INTAKE`, `TRIAGE` 3종 고정 | L940, L1318~L1322 |
| prompt_version | 프롬프트 버전 식별값. 호출마다 기록 | L941, L1311 |
| 예약(RESERVED) | 호출 전 예상 최대비용을 원자적으로 잡아 두는 원장 상태 | L942, L1333~L1334 |
| 질문 템플릿 | INTAKE에서 모델이 ID로만 선택하고 서버가 문구를 렌더링하는 승인된 질문 | L1313, L1321 |
| 수동 모드 | AI 비활성·실패·한도 초과 시 Owner가 직접 작성하는 경로 | L1311~L1312, L1338 |

## §2 DB

### 2.1 소유 테이블 DDL (PRD §6.2 원문)

`ai_runs` (+ 인덱스)

```sql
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
```

### 2.2 상태
`ai_runs.status`: `RESERVED / SUCCEEDED / FAILED / UNKNOWN` (DDL L942).

| 현재 | 이벤트 | 다음 | 근거 |
|---|---|---|---|
| (신규) | 호출 전 예상 최대비용 원자적 예약 | RESERVED | L1333~L1334 |
| RESERVED | 정상 응답, 실제 사용량 정산 | SUCCEEDED | L1334 |
| RESERVED | 실패 | FAILED | L1334 |
| RESERVED | 응답 불명 | UNKNOWN | L1314, L1334 |

- 예약·정산·실패/UNKNOWN 차감 규칙 → `docs/00_common.md` §7 (L1333~L1334).
- `attempt`는 1~2, `UNIQUE(job_id,attempt)`로 작업당 최대 2회 호출 (L939, L949, L1314).
- `usage_month_kst`는 KST 월 1일 날짜 (L947). 금액 단위 microUSD (L945~L946, L1333).
- 보존: 비용 집계 1년(개인정보 최소), 참조 jobs는 1년간 최소 행 보존(payload 비움) (L1428) → `docs/60_files_jobs_webhook.md` §3.3.

### 2.3 관련 트랜잭션 (원문 → `docs/02_db_core.md` §6)
| TX | 적용 | 근거 |
|---|---|---|
| TX13 | workspace lock; AI 일/월 budget·요청 수·동시성 예약(전역 advisory lock 선행); `ai_runs` job/project 일치, 실패/UNKNOWN 포함 비용 기록; 중복 호출 방지 | L1120 |

- 락 순서: 전체 베타 한도용 전역 advisory transaction lock → workspace lock (L1333).

## §3 API

### 3.1 HTTP 엔드포인트
해당 없음(이 문서에 배정된 엔드포인트 없음). AI를 사용하는 엔드포인트 참조 목록:

| 엔드포인트 | 파이프라인 | 소유 문서 |
|---|---|---|
| POST `/app/projects/{pid}/briefings/generate-draft` | BRIEFING | `docs/30_focus_briefing.md` §3 |
| POST `/portal/{public_id}/requests/intake` | INTAKE(질문 작업 outbox) | `docs/40_request_scope.md` §3 |
| POST `/portal/{public_id}/requests/{rid}/submit` | TRIAGE(분석 작업 생성) | `docs/40_request_scope.md` §3 |
| POST `/app/projects/{pid}/requests/{rid}/retry-analysis` | TRIAGE | `docs/40_request_scope.md` §3 |
| GET `/app/projects/{pid}/jobs/{jid}` | 작업 상태 조회 | `docs/60_files_jobs_webhook.md` §3 |

AI 관련 오류 코드: 429 `AI_BUDGET_EXCEEDED`(Retry-After, 수동 접수·회신 fallback), 503 `PROVIDER_UNAVAILABLE`(수동 경로·재시도 안내) (L1147~L1148) → 카탈로그 `docs/00_common.md` §6.

### 3.2 내부 인터페이스 `LLMService` (L1311)
```
generate(pipeline, sanitized_context, schema, limits, prompt_version) -> validated result | typed error
```
- provider-agnostic. 개발 중 LLM mock + 수동 모드 사용 (L1311).
- MVP 실제 공급자 1개, 저비용 텍스트 모델부터 한국어 평가 후 필요 시 같은 공급자 고추론 모델 선택. Claude/Gemini/OpenAI는 후보일 뿐 확정 모델·리전 없음. 실제 공급자·키는 PoC 시점에 결정, 후보 우선순위는 사용자가 지정 (L1311).
- 모델 자동 전환 없음, 승인된 공급자 1개 어댑터 우선 (L73). 공급자 장애 시 다른 공급자로 개인정보 자동 전송 금지 (L1314).
- 공급자 승인 게이트: 공급자 계약, 데이터 보존/학습 설정, 전송 지역, 위탁/국외 이전 및 고객 NDA 검토를 통과할 때만 실사용 AI 활성화. 미통과 시 수동 모드로 기술 검증 가능하나 AI MVP 출시 게이트 미통과 (L1311). 고객 데이터를 모델 학습에 사용하지 않는 계약/설정을 확인한 공급자만 허용 (L1416).

### 3.3 입력 계약 (L1312)
1. allowlisted 필드만 전송. 이름·이메일·IP·URL secret·서명·첨부·키·인증정보 제외.
2. 텍스트 내 민감정보 패턴/비밀 마스킹, 원문은 DB에 보존.
3. 사용자/GitHub 문자열은 데이터로 escape/직렬화, 시스템 지시와 분리. XML/JSON 구분자만으로 보안을 보장하지 않는다.
4. 외부 도구 호출·브라우저·코드 실행·DB 조회 권한 없음.
5. 클라이언트 파이프라인(INTAKE)은 내부 제외조건/가격/계약/AI 판정 미전송.
6. 공급자에 전송할 데이터 미리보기/처리 고지 제공, AI 비활성/수동 처리 경로 제공.
7. 텍스트 전용: 이미지 내용 AI 분석 없음 (L73).
8. 토큰 한도는 모델 토크나이저로 계산. 계약 기준선이 잘릴 경우 명시적 검색/부분 근거 및 NEEDS_CLARIFICATION, 무음 절단 금지 (L1332; 수치 → `docs/00_common.md` §7).

### 3.4 출력 계약 (L1313, L1324)
1. JSON schema + Pydantic strict + 의미 검사(허용 enum, 길이, 근거 ID 존재, 원문 기한/긴급도 보존, 금칙 및 비밀 패턴, URL/HTML 제거). 추가 필드 거부 (L1313, L1318).
2. Prompt injection·정책 위반 시 폐기 후 1회 재시도 또는 고정 질문/수동 처리. 단어 필터만으로 의미 수준 누출 방지를 보장하지 않으며 평가·사람 검토 병행 (L1313).
3. timeout/JSON 실패 포함 총 2회 호출; 응답 불명은 예상 최대 비용을 보수적으로 차감 (L1314).
4. Markdown은 raw HTML 비활성, URL https만, script/onerror/javascript/data 및 외부 이미지 차단, 자동 링크 프리뷰 없음 (L1324).
5. 모델 confidence 숫자 대신 근거 부족 기본값 (L1324).

### 3.5 파이프라인 스키마 (L1318~L1324)

| 파이프라인 | 입력 | 출력 스키마(추가 필드 거부) | 실패/승인 |
|---|---|---|---|
| BRIEFING | 공개 이슈 ID/고객 제목/관측 상태, 기간, Owner 공개 다음 계획 | `{title, summary_md, highlights:[{item_ids,text}], next_steps:[{item_ids,text}]}` | source ID/상태 검증, 임의 날짜·완료 금지. 빈 draft 수동 편집. Owner 승인 publish 및 별도 최종 공유문구 |
| INTAKE | 마스킹된 원문, 공개 milestone ID/고객명 | `{is_clear_enough, category, questions:[{template_id,milestone_id?}]}` (0~2) | 허용 ID만. 임의 가격/거절 문구 없음. 실패 시 고정 질문/skip |
| TRIAGE | 원문·답변, 확정 baseline ID/항목, 제외 규칙, 잔여 수정 횟수 | `{public_summary, items:[{category,summary,urgency,due_text,source_excerpt,milestone_id?,verdict,evidence_item_ids,reason,effort_hint?,reply_accept,reply_out_of_scope}]}` (1~10) | 모든 판단은 제안, 불명확/근거 부족이면 NEEDS_CLARIFICATION. effort_hint '추정/미확정' 표시. 실패 시 수동 하위 항목/회신 |

**BRIEFING 입력 사용 규칙**(완료 후보·금지 진술·빈 기간 호출 없음) → `docs/30_focus_briefing.md` §3 (L252~L254).

**INTAKE 질문 템플릿** (L1313, L1321)
- 모델은 승인된 질문 템플릿 ID + 공개 마일스톤 ID만 선택, 서버가 문구 렌더링(자유 텍스트 직접 노출 금지).
- 템플릿 문구: '어느 기능에 해당하나요?', '기대하시는 동작이나 결과를 알려주세요.', '언제까지 필요한지 알려주세요.'

**TRIAGE 추가 규칙** (L1324)
- `source_excerpt`는 원문/답변에 존재하는 근거 부분(마스킹 후)만 허용.
- `evidence_item_ids`는 선택 baseline의 항목 ID만. 제목만으로 모호한 항목을 범위 외로 단정하지 않는다.
- 감정 순화 결과는 고객용 `public_summary`와 내부 항목 `summary`로 정의, 감정 점수 필드 없음.
- 고객용 `public_summary`는 원문 기반 안전 텍스트로 제한, 검증 실패 시 원문 기반 기본 접수 상태만 반환.
- 고객 화면에서 AI 스코프 제안을 직접 발행하지 않는다. 최초 확정 이후 AI 재실행이 Owner 결정을 덮을 수 없다 (L285).

### 3.6 비용 예약·한도 처리 (L1333~L1334, L1338, TX13 L1120)
1. 실제 모델 단가는 구성으로 관리, `ai_runs` 원장에 microUSD 저장 (L1333).
2. 예약·정산·실패 차감·전역→workspace 락 순서·한도 초과 시 비AI 경로 → `docs/00_common.md` §7 (L1333~L1334, L1338).
3. Redis 장애 시 AI는 fail-closed/503 (L1338).
4. 운영자 경보: AI 80% 예산 (L1439).
5. 한도 수치 → `docs/00_common.md` §7.

### 3.7 관측·로그 (L1314, L1414)
- 3개 파이프라인 공통 관측 항목: 작업 ID, 모델/공급자, prompt 버전, baseline/source revision, latency, 토큰·예상/실제 비용, 오류 코드만.
- 프롬프트/응답 전문을 운영 로그에 남기지 않는다. AI 결과 자체는 필요한 내부 DB 필드에 최소 저장.

## §4 화면

해당 없음(이 문서 소유 화면 없음). AI 관련 화면 상태는 각 소유 문서에 둔다: 브리핑 초안 생성 중/수동 fallback → `docs/30_focus_briefing.md` §4 (L1368); 질문 대기/건너뛰기 → `docs/40_request_scope.md` §4 (L1373); 'AI 실패'만 표시하고 접수 차단 금지 → `docs/80_ui_common.md` §3 (L1397).

## §5 검증 기대값

### T17 — AI 평가·비용·전송 검사 (PRD L1477)
1. 한국어 평가셋: 고정 3개 파이프라인 대상, injection 50개 이상, 정상 50개 이상(혼합 요청·범위 불명확·기한/긴급도·재오픈/미병합·민감 정보 포함) (L1338).
2. 출시 목표(평가셋 실행 결과): 내부 비밀/금지 문구 노출 0건, 근거 ID 유효 100%, 핵심 요구·기한 보존 95% 이상(사람 평가), 확인되지 않은 배포/완료 진술 0건, 구조화 실패 fallback 100% (L1338).
3. 품질 점수는 실측 전 미확정; 평가 결과에 데이터셋 버전/모델 버전을 함께 기록 (L1338).
4. 비용 예약 경쟁: 잔여 예산이 1회분일 때 동시 2건 예약 → 1건만 RESERVED, 다른 1건은 호출 없이 한도 초과 처리 (L1120, L1333).
5. 월 경계: KST 월말 23:59와 익월 00:00 호출의 `usage_month_kst`가 각각 해당 월 1일로 기록되고 월 한도가 분리 집계 (L947, L1332).
6. UNKNOWN: 응답 불명 호출은 `status=UNKNOWN`, 예약 상한(또는 실제) 비용이 차감된 상태로 남음 (L1314, L1334).
7. 같은 job에 3번째 호출 시도 → `UNIQUE(job_id,attempt)`·`attempt BETWEEN 1 AND 2`로 거부 (L939, L949).
8. 한도 초과 상태에서 Visitor 접수 → intake 201·submit 200으로 SUBMITTED 도달(AI 없이), Owner 수동 항목·회신 가능 (L1338).
9. 공급자 요청 payload 검사: 이름·이메일·IP·URL secret·서명·첨부·키·인증정보 미포함, 마스킹 대상 패턴 치환됨; INTAKE 입력에 내부 제외조건/가격/계약/AI 판정 없음 (L1312).
10. INTAKE 출력에 허용되지 않은 template_id 또는 비공개 milestone_id → 폐기, 고정 질문/skip 처리 (L1313, L1321).
11. TRIAGE 출력의 `evidence_item_ids`에 선택 baseline에 없는 ID, 또는 원문에 없는 `source_excerpt` → 검증 실패 처리 (L1324).
12. 운영 로그에 프롬프트/응답 전문 없음 (L1314).

## §6 미결·PRD 불명확

| ID | 내용 | 근거 |
|---|---|---|
| A-01 | PRD L1120 vs L1332~L1333: TX13은 "AI 일/월 budget"이라 하나 §8.3의 비용 한도는 월(workspace 5 USD, 전체 50 USD)만 있고 일 단위는 호출 수(30/day)뿐. "일 budget"이 일 호출 수를 뜻하는지 불명확. → OI-109 | L1120, L1332~L1333 |
| A-02 | 일 호출 수 집계 기준(KST 일 경계, `ai_runs.created_at` 기준 여부)과 FAILED/UNKNOWN 호출의 호출 수 포함 여부 미정. → OI-110 | L1332, L947 |
| A-03 | 프로젝트 동시 1의 강제 수단(DB/Redis) 미정. TX13 "동시성 예약"만 명시. → OI-111 | L1120, L1332 |
| A-04 | UNKNOWN "provider 대사 후 정정"의 기록 방식 미정. `ai_runs`에 `updated_at`·정정 컬럼이 없고 불변 트리거 대상도 아님. → OI-112 | L942~L948, L1334 |
| A-05 | 모델 단가 "구성 관리" 저장 위치(설정 파일/DB) 미정, 해당 테이블 없음. → OI-113 | L1333 |
| A-06 | INTAKE 출력 `category`·`is_clear_enough`의 저장·사용처 미정(`client_requests`에 category 컬럼 없음). 질문 템플릿 ID 값 체계 미정. → OI-013 | L677~L692, L1321 |
| A-07 | 15초 timeout 후 사용하는 "고정 질문"이 어느 템플릿인지 미정. → OI-083 | L283, L1321 |
| A-08 | TRIAGE 출력 중 `verdict`·`evidence_item_ids`·`reason`·`effort_hint`·`reply_accept`·`reply_out_of_scope` 저장 위치 미정(→ `docs/40_request_scope.md` §6 U-09와 동일 쟁점). → OI-013 | L723, L1322 |
| A-09 | BRIEFING 출력 `summary_md`·`highlights`·`next_steps`와 `briefings.title/body_md` 매핑 규칙 미정(→ 30 소유). → OI-114 | L609~L610, L1320 |
| A-10 | 민감정보 마스킹 패턴 목록, 금칙 문구 목록, prompt_version 체계 미정. → OI-115 | L1312~L1313 |
| A-11 | "공급자에 전송할 데이터 미리보기/처리 고지"의 제공 위치(화면·문구) 미정. → OI-116 | L1312 |
| A-12 | 평가셋 저장 위치·형식·버전 관리 방법 미정. → OI-117 | L1338 |
| A-13 | `AI_BUDGET_EXCEEDED`(429)가 어떤 엔드포인트에서 동기 반환되는지 미정(접수는 한도 초과로 막지 않음, L1338). → OI-030 | L1147, L1338 |
| A-14 | LLM 공급자·모델·리전·데이터 처리 계약 미확정(PRD §14.2-3). 토크나이저·단가도 그에 따라 미정. → OI-017 | L1311, L1615 |
| A-15 | 반영 확인: D07(텍스트 전용 AI L73, 공급자 승인 게이트 L1311, 한도 L1332, fallback L1313, 사람 검토 L1313)은 본문에 반영됨. §13 AI-01~AI-07 반영 위치(§8.1~3, §5.3, §10.1)와 일치. AI-04(스크린샷)는 MVP 텍스트 전용으로 L73·L1335에 반영. | L25, L1539~L1540, L1574~L1578 |
