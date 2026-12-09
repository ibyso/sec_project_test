# PRD v2 정적 검수 결과 타당성 재검토

- 재검토일: 2026-12-09
- 검토 대상: `PRD_REVIEW.md` 및 `saas_prd_and_architecture_v2.md` (리비전 2.0)
- 검토 범위: 오류·모순·누락 E01~E29 전체 29건 및 기존 결정 요청 Q01~Q22 전체 22건(별도 평가).
- 검토 방법: PRD 본문·DDL·API·트랜잭션·테스트 규약 교차 대조. 필요한 기술 사실만 하단 공식 문서로 보조 확인하였다.
- 원문 보존: 아래 원본 검수 내용의 ID, 위치, 문제, 수정 제안, 선택지, 권장안, 기존 심각도 및 순서를 그대로 유지하고 `타당성`과 `판정 근거(1줄)`만 항목별로 추가하였다. 기존 검수 문구는 재검토자의 확정 주장이나 승인 요청이 아니다.
- 검증 한계: 실제 PostgreSQL 16 실행·마이그레이션, GitHub API 호출, 사용자 PC 및 저장소 확인은 수행하지 않았다. `CLAUDE.md`, `.claude/agents`, `work/` 및 1차 검수 근거 파일은 제공되지 않아 관련 사실은 미확인으로 판정하였다.
- 별도 판단: B절은 오류 목록이 아니라 결정 요청이므로 누락 방지를 위해 권장안의 타당성을 별도 분류했다. B-4는 ID 없는 참고 사항이라 집계 대상에서 제외했다. 어떠한 수정안이나 정책도 채택·승인하지 않았다.

## 1. 타당성 판단 기준

타당성은 원본의 심각도(영향도)와 별개이며, 원본 문제 주장 또는 권장안이 PRD와 근거에 부합하는 정도를 뜻한다.

| 등급 | 판단 기준 |
|---|---|
| 높음 | 원문에서 오류·누락이 직접 확인되거나, 권장안이 기존 요구에 명확히 부합한다. |
| 중간 | 지적 또는 권장안의 일부가 타당하나 단정이 과도하거나 세부 구현·정책 조건이 남아 있다. |
| 낮음 | 원문에 이미 대응 규칙이 있거나, 근거 자료 미제공으로 확인할 수 없거나, 기존 요구를 변경해야만 성립한다. |
| 없음 | 원문이 지적과 반대되는 정책을 명확히 규정하여 해당 주장을 설계 오류로 볼 근거가 없다. |

※ 자료 미제공으로 확인하지 못한 항목은 `낮음`으로 분류하며, 해당 주장이 거짓이라고 확정하지 않는다. 수정 제안의 적절성은 필요한 경우 근거에서 언급하되 E 등급은 문제 주장에 대한 평가이다.

## 2. 재분류 집계

| 타당성 | 오류·모순·누락(A) | 결정 요청(B) |
|---|---:|---:|
| 높음 | 9 | 5 |
| 중간 | 13 | 10 |
| 낮음 | 6 | 7 |
| 없음 | 1 | 0 |
| 합계 | 29 | 22 |

### 오류 항목 ID별 재분류

| 타당성 | ID |
|---|---|
| 높음 | E01, E06, E08, E11, E14, E24, E27, E28, E29 |
| 중간 | E02, E03, E04, E05, E07, E09, E12, E13, E15, E18, E22, E23, E25 |
| 낮음 | E10, E17, E19, E20, E21, E26 |
| 없음 | E16 |

---

## 3. 원본 검수 내용 및 항목별 재검토

아래는 `PRD_REVIEW.md`의 원문에 재검토 열을 덧붙인 내용이다. 원본의 높음/중간/낮음 소제목은 기존 심각도이며, 새 타당성 등급은 각 행 마지막 두 열에서 확인한다.

# PRD v2 검토 결과 — 오류 사항 및 결정 요청

- 검토 대상: `saas_prd_and_architecture_v2.md` (리비전 2.0, 1,580줄) — 원본은 수정하지 않음
- 검토일: 2026-12-09 / 검토자: head_agent
- 검토 방법: 문서 전체 정적 검토(절 간 교차 대조, DDL·API·상태 전이 일치 확인). DDL을 실제 PostgreSQL에 적용해 보지는 않았음(로컬에 PG 없음) → DDL 관련 지적은 **정적 판단**이다.
- 확인된 사실: §13 추적표는 71건(P0 20 / P1 46 / P2 5)으로 §14.1 기재와 일치. 입력 근거 파일(`saas_prd_and_architecture.md`, `QuietBridge_1차_설계_검수.xlsx`)은 저장소에 없어 원 검수 내용과의 대조는 **미확인**.

---

## A. 오류·모순·누락 (29건)

심각도: **높음** = 구현 시 기능 불능·정책 우회·데이터 고착 / **중간** = 구현자가 임의 해석해야 함 / **낮음** = 표기·정합성

### A-1. 높음 (6건)

| ID | 위치 | 문제 | 수정 제안 | 타당성 | 판정 근거(1줄) |
|---|---|---|---|---|---|
| E01 | §3.3-3, §4.2, §10.2, DDL `otp_mail_secrets` | OTP 재전송 규칙 3중 모순: ① §3.3 "재전송은 같은 challenge" ② §4.2 "새 challenge 발급 시 이전 challenge 무효화" ③ §10.2 OTP 암호문은 "발송 완료 즉시 삭제" → 같은 challenge의 코드를 다시 보낼 수 없음 | 재전송 = 새 challenge 발급(이전 것 revoke), 시간당 3회 한도에 합산 → **Q14** | **높음** | §3.3-3의 동일 challenge 재전송과 §10.2의 발송 완료 즉시 암호문 삭제는 성공 발송 후 사용자 재발송을 양립시키지 못하며, §4.2는 재발송 시 새 challenge 발급 여부를 확정하지 않는다. |
| E02 | §6.2 주석(1024행) vs §6.2 role 주석·§10.2 | "READY 미참조 파일은 보존 담당 정리 worker가 제거"라고 하면서, `qb_retention` membership은 "앱/워커 금지". 미참조 READY 첨부(접수 취소·만료분 포함)를 지울 주체가 없음. §10.2 "취소/만료 후 7일 내 삭제"도 이행 불가 | 증빙(SIGNATURE·PDF)과 일반 첨부(ATTACHMENT)의 삭제 권한을 분리: 첨부 정리용 별도 role(예: `qb_cleanup`) 또는 ATTACHMENT는 트리거 보호 대상에서 제외 | **중간** | §6.2(979~981, 1013~1024행)와 §10.2는 별도 보존 계정의 삭제를 허용하므로 삭제 주체 자체가 없는 것은 아니나, 일반 worker 금지와 정리 worker의 역할 구분 및 단기 삭제 수행 방식이 불명확하다. |
| E03 | §5.1(223행) vs §4.3 GitHub connection | 마지막 성공 sync 30분 초과 시 `STALE`로 표시하는데, §4.3은 `STALE` 시 **쓰기 금지**. GitHub 일시 장애·rate limit만으로 Issue 생성이 막힘. `projects.connection_status` 하나에 "권한/연결 상태"와 "데이터 최신성"이 섞임 | 연결 상태(CONNECTED/REVOKED…)와 최신성(`last_sync_at` 기반 stale 계산)을 분리 → **Q16** | **중간** | §4.3은 STALE 쓰기 금지, §5.1은 30분 초과 STALE 표시를 명시해 최신성과 연결 상태의 혼용 가능성이 있으나, 표시가 반드시 DB 상태 전이인지 불명확하고 쓰기 차단 자체는 안전 정책일 수 있다. |
| E04 | DDL `workspaces`, §7.2 `/app/me`(소유 workspace 목록) | 사용자당 workspace 수 제한 없음. `uq_workspace_active_project`·AI 예산(월 5 USD/workspace)이 workspace 단위라 workspace를 여러 개 만들면 D10(활성 프로젝트 1개)과 AI 한도 우회 | MVP는 `UNIQUE(owner_user_id)` → **Q09** | **중간** | §6.2의 `workspaces.owner_user_id`는 UNIQUE가 아니고 한도는 workspace 단위이나 §2.2도 workspace 단위 정책이며 §7.2에는 추가 workspace 생성 API가 없어 실제 우회 경로는 확인되지 않는다. |
| E05 | DDL `users.email NOT NULL`, §4.2 "검증된 이메일", §5.1 권한 목록 | 검증 이메일을 필수로 받으려면 GitHub App에 계정 권한 **Email addresses: read**가 필요한데 §5.1 권한 목록에 없음. 공개 이메일이 없는 사용자는 가입 불가 | 권한 추가 또는 email nullable → **Q08** | **중간** | §5.1 권한에 이메일 읽기가 없고 `users.email`은 필수이며 GitHub 이메일 조회에는 해당 권한이 필요하지만 [S1], §4.2는 별도 이메일 검증도 허용하므로 가입 불가를 단정할 수 없다. |
| E06 | DDL `webhook_inbox` vs §3.3-2 | §3.3은 모든 작업을 lease/attempt/`lease_token`으로 claim한다고 하나 `webhook_inbox`에는 status만 있음. 처리 중 worker가 죽으면 `RUNNING`에 영구 고착, 재시도 횟수도 기록 불가 | inbox는 수신 기록만 하고 처리는 `jobs`(dedupe_key=`webhook:{delivery_id}`)로 위임하거나 lease 컬럼 추가 | **높음** | §3.3-2의 lease·attempt·fencing 규약과 달리 §6.2 `webhook_inbox`에는 해당 필드가 없고 §7.7에도 `jobs` 위임 또는 RUNNING 복구 연결 규칙이 명시되지 않는다. |

### A-2. 중간 (14건)

| ID | 위치 | 문제 | 수정 제안 | 타당성 | 판정 근거(1줄) |
|---|---|---|---|---|---|
| E07 | §5.2, T08 | "Owner가 휴무 기간/예외 공지를 수동 설정"하는데 테이블·API 없음(`response_notice` 200자만 존재). T08 "휴일 안내" 검증 불가 | → **Q13** | **중간** | §5.2의 휴무 기간을 저장·설정하는 계약은 §6.2 및 §7.2~3에 없지만 `response_notice`가 있어 T08의 단순 휴일 안내 표시 자체는 검증 가능하다. |
| E08 | §2.2, §7.2 callback, §7.7 | "초대/승인된 파일럿 개발자"·"beta 허용 대상 확인"을 저장할 곳(테이블/설정)이 없음 | → **Q10** | **높음** | §2.2의 승인 대상 제한, §7.2 callback의 beta 확인, §7.7 내부 CLI 규정은 존재하나 허용 대상의 저장소나 판정 기준이 §6.2 및 설정 계약에 정의되지 않는다. |
| E09 | §5.4 vs §7.5 POST reviews | §5.4는 고객용 제목/설명·필수 동의 2개 전문을 저장한다고 하나 API 입력에 title/description이 없고, `consent_version`이 참조할 동의 문구 저장소(테이블/상수)가 정의되지 않음 | 입력에 `client_title`,`client_description` 추가, 동의 문구는 코드 상수+버전으로 관리 | **중간** | §7.5에는 검수 제목·설명 입력과 `consent_version`의 문구 매핑이 없으나 §6.2 `milestones`의 고객용 제목·설명과 `review_versions.snapshot`을 활용할 여지가 있어 입력 추가가 유일한 해법은 아니다. |
| E10 | 프로젝트 `CLAUDE.md` vs PRD §7.1·§7.8·§5.4 | 프로젝트 지침은 "시간대 Asia/Seoul, ISO 8601 `+09:00` 고정", PRD는 API를 RFC3339 **UTC**(`Z`)로 정의 | → **Q04** | **낮음** | §7.1·§7.8의 API UTC와 §5.4의 해시 UTC는 확인되나 `CLAUDE.md` 미제공으로 외부 지침 충돌은 확인할 수 없고 §2.2의 KST 외부 표시는 API UTC와 양립 가능하다. |
| E11 | §5.2, §7.3 GET focus, §7.8 DTO | 집중 세션의 `next_reply_at`과 정기 확인 슬롯의 "다음 슬롯" 중 무엇을 `next_check_at`으로 보여줄지 우선순위 없음 | → **Q12** | **높음** | §5.2는 집중 세션의 다음 확인 시각과 정기 슬롯을 각각 정의하고 §7.3·§7.8은 단일 `next_check_at`을 반환하지만 두 시각의 선택 우선순위는 명시하지 않는다. |
| E12 | §5.2, DDL `uq_open_briefing` | 프로젝트당 DRAFT 1개 제약 때문에 예약 초안이 열려 있으면 정정 브리핑·수동 공지를 만들 수 없음. 수동 공지 발행이 watermark를 전진시키는지도 미정 | 정정/공지를 별도 kind로 두고 DRAFT 제약은 정기 브리핑에만 적용, 공지는 watermark 불변 | **중간** | §5.2 및 `uq_open_briefing`은 열린 DRAFT 1개를 의도적으로 강제하고 §7.3은 정정 초안 생성을 허용하므로 동시 초안 제한은 실제이나 일반 발행 시 watermark 전진 규칙은 이미 존재한다. |
| E13 | §4.3 Project vs §7.6 머리말 | PAUSED에서 이미 READY인 검수 버전을 고객이 승인/반려할 수 있는지 불명(§4.3 "ACTIVE만 검수", §7.6 "PAUSED 증빙 다운로드 가능"만 언급) | → **Q15** | **중간** | §4.3의 PAUSED 규칙은 읽기 및 Owner의 기존 회신·철회만 명시하고 §7.6도 ACTIVE 쓰기 제한을 규정하므로 기존 READY 승인·반려 허용의 근거는 없으며 행위별 명시가 부족하다. |
| E14 | §4.3 Project | DRAFT 프로젝트를 폐기하는 전이가 없음(잘못 만든 DRAFT 정리 불가, DRAFT는 수 제한도 없음) | `DRAFT → ARCHIVED`(또는 삭제) 전이 추가 | **높음** | §4.3에 DRAFT 폐기 전이가 없고 §7.2의 프로젝트 상태 변경 API에도 DRAFT 폐기 동작이 없으므로 개별 DRAFT 정리 경로가 정의되지 않는다. |
| E15 | §5.1 진행률 | 분자 조건이 `state_reason=completed`뿐. GitHub에서 state_reason이 NULL인 닫힌 이슈(도입 이전 이슈 등)는 영구 미완료로 집계 | → **Q11** | **중간** | §5.1은 `closed` 및 `state_reason=completed`만 분자에 포함하고 §6.2는 NULL을 허용하므로 닫힌 NULL 이슈가 존재하면 제외되지만 실제 레거시 사례와 완료 여부는 미확인이다. |
| E16 | §5.1 진행률 | 분모가 **최초** 기준선 고정이라, 후속 기준선에서 합의로 빠진 항목도 분모에 남아 100% 도달 불가 | → **Q11** | **없음** | D05·§5.1·§7.8은 최초 공개 계약 기준선 완료율을 의도적으로 정의하며 현재 공개 여부에 따라 분모가 달라지므로 후속 기준선 기준 산식은 오류 수정이 아닌 정책 변경이다. |
| E17 | §4.3 PDF vs DDL `pdf_artifacts` | §4.3은 `FAILED → PENDING`(같은 행 재사용), DDL은 `generation` + `UNIQUE(signoff_id,generation)` + "결과 파일 별도 기록"(새 행). 재시도 모델이 둘 중 무엇인지 모호 | FAILED 재시도는 같은 행, READY 이후 재생성(무결성 사고)만 새 generation으로 명문화 | **낮음** | §4.3의 FAILED→PENDING, READY 불변, §7.5의 FAILED 재시도 또는 무결성 사고 재생성, §6.2의 generation 제약은 양립하며 구체적인 행 선택 규칙만 명시되지 않는다. |
| E18 | DDL `ai_runs.job_id → jobs`, §10.2 | `ai_runs` 1년 보존인데 `jobs`는 성공 30일 후 삭제 → FK 때문에 jobs 삭제 실패. §10.2가 인지만 하고 해결책 없음 | `ai_runs.job_id`를 FK 없는 참조값으로 두거나 jobs 최소 행 보존 규칙 확정 | **중간** | §6.2의 FK와 §10.2의 30일/1년 보존기간은 실제 제약이나 §10.2(1394행)가 집계 후 원장 또는 작업 최소 참조 행 보존을 명시해 해결책이 없다는 주장은 부정확하고 세부 방식만 미확정이다. |
| E19 | DDL 트리거 `pg_has_role(...,'qb_retention',...)` | `qb_retention` role이 없는 DB(테스트 DB 포함)에서는 함수 호출이 "role does not exist" 오류. §6.2는 role 생성을 "별도 인프라 마이그레이션"으로 미룸 | Alembic 최초 리비전에서 `NOLOGIN` role을 존재 확인 후 생성(권한 부여는 인프라) | **낮음** | §6.2(979~981행)는 role 생성의 별도 인프라 마이그레이션을 지정하고 §6.3(1066행)는 사전 생성을 필수로 하므로 누락된 환경의 위험은 있으나 설계상 미정으로 볼 수 없다. |
| E20 | §3.2 vs `.claude/agents` | PRD 디렉터리는 `quietbridge/backend…`, 에이전트 정의는 저장소 루트 `backend/`·`frontend/`·`tools/` 기준 | → **Q18** | **낮음** | §3.2의 `quietbridge/` 구조는 확인되나 `.claude/agents` 원문 및 실제 저장소 루트가 미제공되어 경로 불일치를 확인할 수 없다. |

### A-3. 낮음 (9건)

| ID | 위치 | 문제 / 제안 | 타당성 | 판정 근거(1줄) |
|---|---|---|---|---|
| E21 | §6.3 TX09, DDL `review_events` | 새 검수 요청 시 기존 READY 자동 철회 → `review_events.reason`(nonempty)·`owner_id` 필요. 자동 철회 사유 문구 정의 필요 | **낮음** | TX09의 자동 철회와 `review_events`의 owner 및 nonempty reason 요건은 확인되나 요청 Owner를 기록하고 비어 있지 않은 사유를 생성할 수 있어 고정 문구 미정은 기능 모순이 아니다. |
| E22 | DDL `baselines.change_reason` | 최초(원계약) 버전에도 nonempty 사유 강제(문서는 후속만 필수). `revision_policy`는 기본값 없음 → DRAFT 생성 시 값 필요 | **중간** | §5.1은 후속 기준선 변경 사유를 필수로 설명하지만 `baselines.change_reason`은 최초 DRAFT에도 nonempty를 강제하며 `revision_policy`도 필수여서 초기 생성 입력 규칙의 구체화가 필요하다. |
| E23 | §7.2 PATCH milestones | 다른 엔티티는 `expected_version`(row_version)인데 milestones만 `expected updated_at`(테이블에 row_version 없음) — 동시성 규약 불일치 | **중간** | §7.1의 PATCH `expected_version` 공통 규약과 §7.2의 milestone `expected updated_at`은 실제 표기가 다르나 §6.2의 `updated_at`으로 별도 동시성 검증은 가능하다. |
| E24 | §6.3 TX04 | "중복 요일 제거" → 테이블은 요일당 복수 시각 허용. "(요일, 시각) 중복 거부"가 맞음 | **높음** | TX04의 중복 요일 제거는 §6.2 `response_slots`의 `(project_id,iso_weekday,local_time)` 기본키와 §7.3의 슬롯 중복 거부 규약이 허용하는 동일 요일의 서로 다른 시각을 제한한다. |
| E25 | §5.3-5, §2.1 M3 | "원문 감정 점수 미노출"이라 했으나 감정 점수 필드는 어떤 스키마에도 없음. M3 "감정 순화" 결과가 어디에 저장·표시되는지 불명(TRIAGE `summary`로 보임) | **중간** | §2.1은 감정 순화를 요구하지만 §8.2 TRIAGE의 `summary`·`public_summary`와 순화 결과의 관계를 명시하지 않으며 §5.3의 감정 점수 미노출 규정 자체는 점수 필드 생성을 요구하지 않는다. |
| E26 | §5.4 "직급 선택" vs DDL `signer_title` | 선택지 목록 미정의(DB는 자유 텍스트 100자) | **낮음** | §5.4의 직급 선택 표현은 있으나 §7.6의 `title?` 및 §6.2의 nullable `signer_title`은 선택적 자유 입력과 양립하며 고정 선택지 사용이 필수라는 근거는 없다. |
| E27 | §5.4(298행) | 오탈자 "승인자는 아니면" → "승인자가 아니면" | **높음** | §5.4(298행)에 실제로 “승인자는 아니면”이 기재되어 있어 조사 오탈자 지적이 원문과 일치한다. |
| E28 | DDL 첫 줄 `pgcrypto` | PG13+에서 `gen_random_uuid()`는 코어 함수라 확장 불필요(관리형 DB에서 확장 제한 가능) | **높음** | §6.2에서 `pgcrypto`의 별도 기능 사용은 확인되지 않고 PostgreSQL 16 공식 문서가 `gen_random_uuid()`의 코어 함수 제공을 확인하므로 해당 확장은 현재 DDL의 UUID 생성에 불필요하다 [S2]. |
| E29 | DDL `projects.briefing_days` | 중복 요일(`{2,2}`) 허용. 서비스 검증 또는 정렬·중복 제거 규칙 필요 | **높음** | §6.2 `projects.briefing_days`의 길이·NULL·요일 범위 CHECK는 배열 중복을 차단하지 않으며 [S3], §7.2와 §6.3에 이 배열의 중복 처리 규칙이 없다. |

---

## B. 시작 전 결정 요청 (22건)

각 항목에 **권장안**을 적었다. 권장안대로 진행해도 되면 "권장안대로"라고만 답하고, 바꿀 항목만 번호로 알려주면 된다.

### B-1. 개발 환경·설치 (설치는 사용자 승인 필요)

현재 PC 확인 결과(2026-12-09): Python 3.12.13·3.14(uv 관리), uv 0.11, Node 24.19, npm 11.17, git 2.55 **있음** / Docker, PostgreSQL, Redis, gh CLI **없음**.

| ID | 결정 사항 | 선택지 | 권장안 | 타당성 | 판정 근거(1줄) |
|---|---|---|---|---|---|
| Q01 | 로컬 PostgreSQL 16·Redis 구성 | (a) Docker Desktop 설치 후 `docker-compose` (b) PG16 Windows 설치 + Redis 대체(Memurai/WSL) (c) WSL2 안에 설치 | (a) — PRD §3.2가 compose 전제, 아래 Q02·Q05도 함께 해결 | **중간** | §3.1~2의 PG16·Redis·compose 구성과 권장안은 부합하나 실제 PC 설치 현황 및 Docker Desktop 실행 가능 여부는 별도 확인되지 않는다. |
| Q02 | WeasyPrint(PDF) 실행 위치 — Windows에서는 GTK/Pango 런타임 별도 설치 필요 | (a) PDF 렌더러를 컨테이너로 실행 (b) Windows에 GTK 설치 (c) PDF는 Week 5까지 보류 | (a) — §3.1 "네트워크 차단 별도 렌더 프로세스"와도 일치 | **중간** | §3.1·§5.4의 격리 PDF 렌더러와 컨테이너는 부합하고 Windows Python 설치 시 Pango 의존성도 확인되나 [S5], 별도 실행 파일 등 대안이 있어 GTK 설치나 컨테이너가 절대 필수는 아니다. |
| Q03 | 패키지·포트·DB 이름(`work/PROJECT.md` 기입값) | — | 백엔드 uv(Python 3.12), 프런트 npm / 포트 백엔드 8000, 프런트 5173 / DB `quietbridge_dev`, 테스트 `quietbridge_test` | **중간** | §3.1의 Python 3.12·React/Vite 스택과 권장안은 양립하지만 패키지 관리자·포트·DB 이름 및 `work/PROJECT.md`는 PRD에서 확정되지 않았다. |
| Q05 | 외부 인프라의 로컬 대체(KMS·S3·메일) | — | 개발 단계는 어댑터 뒤에 로컬 대체: KMS=로컬 키 파일 기반 envelope, S3=MinIO, 메일=Mailpit(모두 compose). 운영 공급자는 Gate 전 결정(Q20) | **중간** | §3.2는 로컬 테스트용 스토리지·메일을 전제하고 §3.1·§5.4는 KMS·스토리지를 요구하나 구체적 대체 제품 및 로컬 키 구현은 확정되지 않았다. |
| Q07 | GitHub App(개발용) 등록과 로컬 웹훅 수신 | (a) 사용자가 GitHub App 직접 등록 + smee.io 등 중계 (b) M0 초반은 웹훅 없이 수동 sync만 | GitHub App 등록은 사용자 계정 작업이므로 사용자가 직접 수행, 웹훅 중계 도구 선택은 Week 2 직전에 다시 확인 | **중간** | §11 Week 1~2는 GitHub App PoC·웹훅 구현을 요구하므로 개발용 앱과 수신 방식 결정은 적절하나 등록 수행 주체 및 중계 도구 선택 시점은 확정되지 않았다. |
| Q17 | 첨부 악성코드 스캔(§8.3 "스캔") | (a) ClamAV 컨테이너 (b) MVP 개발 중엔 인터페이스만, Gate 전 결정 | (b) | **중간** | §8.3·§10.1·§11 T16은 실제 스캔을 요구하므로 개발 중 인터페이스 우선은 가능하지만 출시 전 실제 스캔 및 검증을 완료한다는 전제가 필요하다. |

### B-2. 범위·일정·구조

| ID | 결정 사항 | 권장안 | 타당성 | 판정 근거(1줄) |
|---|---|---|---|---|
| Q06 | 첫 작업 범위 | §11 Week 순서를 따르되 **1단계 = 기반(모노레포·DDL 마이그레이션·OAuth/세션·테넌트 격리 테스트)** 까지만 진행하고 보고 후 다음 단계 승인. 6주는 목표로만 취급 | **중간** | §11 Week 1과 기반 작업은 부합하고 6주는 목표로 명시되어 있으나 첫 단계에서 PoC 등을 제외하는 범위 및 단계별 사용자 승인 방식은 원문이 정한 규칙은 아니다. |
| Q18 | 디렉터리 구조(E20) | 저장소 루트에 `backend/`, `frontend/`, `infra/`, `tools/`, `docs/` (PRD의 `quietbridge/` 래퍼 제거, 에이전트 정의와 일치) | **낮음** | §3.2의 디렉터리는 확인되지만 `.claude/agents`와 저장소 루트 미제공으로 래퍼 제거 및 추가 디렉터리의 필요성을 검증할 수 없다. |
| Q19 | git 브랜치·커밋 | 현재 브랜치 `master`(커밋 없음), 기본 브랜치는 `main`으로 표시됨. `main`으로 첫 커밋 후 작업 단위별 브랜치, 커밋은 요청 시에만 | **낮음** | 현재 브랜치·커밋 현황을 직접 확인할 저장소 정보가 없으며 브랜치·커밋 운영 방식은 PRD에 정해져 있지 않다. |
| Q21 | PRD 오류 반영 방식 | 원본 PRD는 수정하지 않고, 확정 결정은 `work/DECISIONS.md`, 정정된 계약은 `docs/`(00_common → DB → API → 화면)에 기록. 이후 `docs/`가 PRD보다 우선 | **낮음** | §0은 PRD·DB·API의 동시 변경을 요구하지만 `work/DECISIONS.md`나 `docs/`의 우선권은 정하지 않았으므로 권장안은 별도 문서 운영 정책이다. |
| Q22 | 비어 있는 `work/` 문서 | `HANDOFF.md`·`ROADMAP.md`·`TASKS.md`·`DECISIONS.md`가 없음 → 결정 확정 후 head_agent가 생성 | **낮음** | 해당 `work/` 파일의 실제 존재 여부 및 작성 주체를 확인할 저장소가 제공되지 않았고 PRD도 해당 파일 생성을 필수로 규정하지 않는다. |

### B-3. 제품·설계 결정 (오류 수정 방향)

| ID | 관련 | 결정 사항 | 권장안 | 타당성 | 판정 근거(1줄) |
|---|---|---|---|---|---|
| Q04 | E10 | 시간 표기 | DB는 `timestamptz`, **API 입출력은 `+09:00` ISO 8601**(프로젝트 지침 우선). 단 검수 스냅샷 해시 정규화(JCS)는 결정성을 위해 UTC `Z` 고정 유지 | **낮음** | §7.1의 API UTC와 §5.4의 JCS UTC는 명시되어 있으나 `CLAUDE.md`가 미제공되어 API를 +09:00으로 변경할 근거가 검증되지 않는다. |
| Q08 | E05 | Owner 이메일 | GitHub App 계정 권한 `Email addresses: read` 추가 + primary·verified 이메일 저장. 이메일은 연락용일 뿐 계정 식별·병합에는 쓰지 않음 | **높음** | §4.2의 검증 이메일·불변 GitHub ID 정책과 `users.email NOT NULL`에 부합하며 GitHub 이메일 조회의 읽기 권한은 공식 문서로 확인된다 [S1]. |
| Q09 | E04 | 사용자당 workspace | MVP는 1개(`UNIQUE(owner_user_id)`), 로그인 시 자동 생성 | **중간** | M0와 D10의 단일 Owner·활성 프로젝트 제한 취지에 부합하나 §2.2의 명시된 한도는 workspace 단위이므로 사용자당 1개 UNIQUE는 추가 정책 확정이 필요하다. |
| Q10 | E08 | 베타 허용 대상 | DB 테이블 `beta_allowlist(github_user_id)` + 내부 CLI로 등록(§7.7 "내부 CLI" 원칙과 일치) | **높음** | §2.2·§7.2의 beta 대상 확인과 §7.7의 내부 CLI 규칙에 부합하며 허용 대상의 저장 방식을 구체화하는 합리적 권장안이다. |
| Q11 | E15·E16 | 진행률 산식 | ① `state=closed AND state_reason IN ('completed', NULL)`을 완료로 계산 ② 분모는 **현재 확정 기준선**의 공개 Issue(원계약 고정 대신). 추가 합의 항목을 분모에 넣지 않으려면 기준선 항목에 `origin=ORIGINAL/ADDED` 구분 | **낮음** | §5.1의 원계약 분모는 의도된 정책이고 권장안의 `IN ('completed', NULL)`은 SQL에서 NULL을 참으로 판정하지 않으므로 [S4], 제시된 산식 그대로는 E15를 해결하지 못한다. |
| Q12 | E11 | `next_check_at` 우선순위 | 집중 중이면 `focus.next_reply_at`, 아니면 다음 정기 슬롯, 둘 다 없으면 "확인 예정 시간 미설정" | **높음** | §5.2의 집중 확인 예정 시각·정기 슬롯·미설정 표시를 §7.3의 단일 `next_check_at`에 연결하는 우선순위로서 타당하다. |
| Q13 | E07 | 휴무 공지 | MVP는 `response_notice`(자유 문구)만으로 대체, 휴무 기간 테이블은 만들지 않음. T08 "휴일 안내"는 공지 문구 표시로 검증 | **중간** | §6.2·§7.2의 `response_notice`로 공지 표시는 가능하나 §5.2의 휴무 기간 수동 설정을 제외하는 것은 기존 기능 범위에 대한 별도 결정이다. |
| Q14 | E01 | OTP 재전송 | 재전송 = 새 challenge 발급 + 이전 challenge revoke, 60초 간격·시간당 3회 한도 공유 | **높음** | §4.2의 이전 challenge 무효화와 60초·시간당 3회 제한 및 §10.2의 암호문 즉시 삭제를 유지하면서 사용자 재발송 규칙을 정합화하는 권장안이다. |
| Q15 | E13 | PAUSED 중 검수 | PAUSED에서도 이미 READY인 버전의 승인/반려는 허용(신규 검수 요청만 금지) | **낮음** | §4.3의 PAUSED 읽기 및 Owner 기존 회신·철회 중심 규칙과 달리 고객 승인·반려 쓰기를 허용하는 것은 명시적 제품 정책 변경이다. |
| Q16 | E03 | GitHub 연결 상태 | `connection_status`는 권한·설치 상태만 표현, 최신성은 `last_sync_at`으로 별도 계산. Issue 생성은 REVOKED일 때만 차단 | **중간** | §5.1의 최신성과 연결 권한을 분리하는 방향은 타당하나 REVOKED만 쓰기 차단하면 §4.3·§5.1의 PENDING 및 설치 일시정지 등 권한 재검증 규칙을 충분히 반영하지 못한다. |
| Q20 | §8.1, §10.1 | 운영 공급자(LLM·메일·스토리지·KMS·호스팅) | 개발 중엔 LLM mock + 수동 모드로 구현하고, 실제 공급자·키는 Week 1 PoC 시점에 별도 결정. LLM 후보 우선순위는 사용자가 지정 | **높음** | §8.1은 공급자 승인 전 수동 기술 검증을 허용하고 §11은 Week 1 PoC 및 출시 전 실제 공급자 검증을 요구하므로 단계적 결정 방향이 부합한다. |

### B-4. 출시 전까지 미뤄도 되는 항목(참고)

법률 검토(개인정보 국외 이전·전자서명법), 증빙 보존기간(3년 제안), 처리방침, KPI 수치, AI 예산 수치, SLO 수치 — PRD가 "초기 제안값"으로 둔 값은 그대로 쓰고 출시 게이트 전에 확정한다.

---

## 4. 기술 사실 보조 확인 자료

아래 자료는 기존 지적의 기술적 타당성을 확인하기 위한 용도로만 사용하였다. 새 문제 항목이나 변경 요구는 추가하지 않았다.

- [S1] GitHub Docs — [REST API endpoints for emails](https://docs.github.com/en/rest/users/emails?apiVersion=2022-11-28): GitHub App 사용자 토큰의 이메일 목록 조회 권한 (E05, Q08).
- [S2] PostgreSQL 16 — [F.28. pgcrypto](https://www.postgresql.org/docs/16/pgcrypto.html): `gen_random_uuid()` 코어 함수 제공 (E28).
- [S3] PostgreSQL 16 — [9.19. Array Functions and Operators](https://www.postgresql.org/docs/16/functions-array.html): 배열 포함 연산의 중복 처리 (E29).
- [S4] PostgreSQL 16 — [9.24. Row and Array Comparisons](https://www.postgresql.org/docs/16/functions-comparisons.html): `IN`과 NULL의 판정 규칙 (Q11).
- [S5] WeasyPrint — [First Steps, Windows](https://doc.courtbouillon.org/weasyprint/v68.0/first_steps.html): Windows 실행 파일 및 Python 라이브러리의 Pango 설치 방법 (Q02).
