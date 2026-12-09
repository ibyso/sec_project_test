# PRD v2 검토 결과 V2 — 타당성 재검토 교차 검증 반영

- 작성일: 2026-12-09 / 작성: head_agent
- 입력: `work/PRD_REVIEW.md`(V1, E01~E29·Q01~Q22), `work/PRD_REVIEW_VALIDITY.md`(타당성 재검토, 이하 VALIDITY), 원본 `saas_prd_and_architecture_v2.md`(수정하지 않음)
- 방법: VALIDITY의 판정 근거를 항목마다 PRD 원문(절·행 번호)과 다시 대조했다. VALIDITY가 "자료 미제공"으로 낮게 판정한 항목은 저장소의 실제 파일(`CLAUDE.md`, `.claude/agents/*.md`, `work/*`, `git` 상태)로 확인했다.
- 한계: 정적 검토다. DDL을 PostgreSQL에 적용하지 않았고(로컬 PG 없음) GitHub API를 호출하지 않았다 → DDL 동작 관련 판단은 **미확인**(정적 판단).
- 이 문서가 V1을 대체한다. 사용자 답변은 이 문서의 **C절 결정 목록**(Q01~Q26)으로 받는다.

---

## A. 교차 검증 요약

### A-1. VALIDITY 판정에 대한 결론

| 구분 | 건수 | 항목 |
|---|---:|---|
| VALIDITY 판정에 동의 | 오류 25 / 결정 17 | 아래 A-2에 없는 항목 |
| 판정 상향(VALIDITY가 근거 미제공으로 낮게 본 것 → 저장소로 확인됨) | 오류 2 / 결정 5 | E10, E20 / Q04(부분), Q09, Q18, Q19, Q21 |
| 판정 하향(VALIDITY보다 약하게 봄) | 오류 1 | E01 |
| 동의하되 문제 정의를 바꿈 | 오류 1 | E02 |
| VALIDITY 지적을 받아들여 권장안 수정 | 결정 6 | Q11, Q13, Q14(근거), Q15, Q16, Q17 |
| 종결 | 오류 3 / 결정 1 | E16, E26, E27 / Q22 |

### A-2. 판정을 바꾼 항목과 근거

| ID | VALIDITY | V2 | 근거 |
|---|---|---|---|
| E01 | 높음 | **중간** | §3.3-3의 "재전송 시 같은 challenge"는 §3.3(외부 작업 재시도·dedupe 규약) 문맥상 **발송 작업 재시도**로 읽힌다. 사용자 재발송은 §4.2 "재발송 60초·시간당 3회, 새 challenge 발급 시 이전 challenge 무효화"가 따로 규정한다. 두 해석을 구분하면 §10.2 "발송 완료 즉시 암호문 삭제"와도 양립한다. 3중 모순이 아니라 **용어 모호**다. 명문화는 여전히 필요(Q14). |
| E02 | 중간 | 중간(재정의) | VALIDITY 지적대로 삭제 주체(보존 전용 계정)는 있다(§6.2 979~981행, §10.2 1394행). 실제 문제는 **최소 권한**: 취소·만료 첨부(7일 내)·미참조 READY 파일 같은 **일상 정리**를 하려면 증빙(signoffs·review_versions 등) 삭제권까지 가진 `qb_retention` 계정으로 돌려야 한다. → 새 결정 Q23 |
| E10 | 낮음 | **높음** | 프로젝트 `CLAUDE.md` "데이터" 원칙에 "시간대 `Asia/Seoul`(ISO 8601 `+09:00`)로 고정"이 실제로 있다. PRD §7.1은 "RFC3339 UTC". 충돌 확인됨. 단 `+09:00`도 RFC3339 형식이므로 **오프셋 선택 문제**이지 형식 충돌은 아니다(Q04). |
| E20 | 낮음 | **높음** | `.claude/agents/backend-dev.md`(수정 범위 `backend/**`, `tools/**`), `frontend-dev.md`(`frontend/**`)가 저장소 루트 기준이고, 저장소 루트에 `quietbridge/` 디렉터리는 없다. PRD §3.2는 `quietbridge/` 하위. 불일치 확인됨. |
| Q04 | 낮음 | 중간 | 지침 존재는 확인됨(위 E10). 다만 PRD 계약(UTC)을 바꾸는 결정이라 사용자 확정 필요. |
| Q09 | 중간 | **높음** | §7.2 callback이 "초기 workspace 생성(**중복 로그인은 기존 사용**)"을 이미 규정한다. 동시 로그인 2건이 각각 workspace를 만드는 경쟁을 막으려면 DB `UNIQUE(owner_user_id)`가 필요하다. 새 정책이 아니라 **기존 규정의 원자적 구현**이다. |
| Q18 | 낮음 | **높음** | E20과 같은 근거. |
| Q19 | 낮음 | 중간 | `git` 확인: 현재 브랜치 `master`, 커밋 없음("does not have any commits yet"), 기본 브랜치 `main`. 운영 방식은 PRD 밖이므로 사용자 선택 사항. |
| Q21 | 낮음 | **높음** | 프로젝트 `CLAUDE.md` "계약 우선: `docs/` 계약에 없는 API·필드는 가정하지 않는다"와 `.claude/guides/CONTEXT.md` docs 규칙이 `docs/` 계약 운영을 이미 정한다. PRD §0의 "§2·§4·§6·§7 동시 변경" 원칙은 정정 계약을 `docs/`에서 계층별(DB→API→화면)로 함께 쓰는 방식과 부합. |

### A-3. VALIDITY에 동의한 핵심 지적(권장안 수정으로 반영)

- **E16 없음**: §5.1 "추가 합의 작업은 별도 마일스톤/브리핑으로 표시(**원계약 분모 변경 없음**)"·D05가 최초 기준선 분모를 의도적으로 정의한다 → V1 Q11 ②(분모를 현재 기준선으로) **철회**.
- **Q11 SQL 오류**: `state_reason IN ('completed', NULL)`은 NULL 행을 매칭하지 않는다. 쓰려면 `state_reason = 'completed' OR state_reason IS NULL`.
- **Q15**: PAUSED 중 고객 승인·반려 허용은 §4.3("ACTIVE만 신규 요청/검수/발행", PAUSED는 "Owner 기존 회신/철회만")을 바꾸는 정책 변경이다.
- **Q16**: "REVOKED일 때만 쓰기 차단"은 PENDING·설치 일시정지(§5.1 220행 "suspend/remove … STALE/REVOKED 및 쓰기 중단")를 놓친다.
- **Q13**: `response_notice`만 남기는 것은 §5.2 "휴무 기간 수동 설정"의 범위 축소다.
- **Q17**: 인터페이스 우선은 가능하나 §11 T16 출시 게이트 전 실제 스캔이 전제다.

---

## B. 오류·모순·누락 갱신 (E01~E29)

처리 구분: **결정** = C절 개별 결정 필요 / **정정묶음** = C절 Q24로 일괄 승인 / **구현메모** = PRD 규정 범위 안의 구현 규칙(승인 불요, `docs/`에 기록) / **종결** = 조치 없음

심각도는 영향도(V1 기준 유지, 바뀐 것만 표시). 타당성은 V2 교차 검증 결과.

### B-1. 조치 필요

| ID | 요지(V2 기준) | 심각도 | 타당성(VALIDITY→V2) | 처리 |
|---|---|---|---|---|
| E01 | OTP "재전송" 용어가 작업 재시도/사용자 재발송으로 갈림 | 높음→**중간** | 높음→중간 | 결정 Q14 |
| E02 | 일상 첨부 정리가 증빙 삭제권(`qb_retention`)을 요구 → 최소 권한 위배 | 높음 | 중간(재정의) | 결정 Q23 |
| E03 | `STALE`이 "권한 문제"와 "30분 동기화 지연"을 함께 뜻해, 지연만으로 Issue 쓰기 차단 | 높음 | 중간 | 결정 Q16 |
| E04 | workspace 다중 생성 경로는 API에 없으나 callback 동시 실행 경쟁을 DB가 막지 못함 | 높음→**중간** | 중간 | 결정 Q09 |
| E05 | 이메일 필수인데 GitHub App 이메일 권한 없음(§4.2 "별도 검증"은 API·테이블 없음) | 높음 | 중간 | 결정 Q08 |
| E06 | `webhook_inbox`에 lease/attempt 없음 → RUNNING 고착 | 높음 | 높음 | 정정묶음 Q24-1 |
| E07 | 휴무 기간 저장·API 없음 | 중간 | 중간 | 결정 Q13 |
| E08 | beta 허용 대상 저장소 없음 | 중간 | 높음 | 결정 Q10 |
| E09 | 검수 고객용 제목·설명 입력 없음, `consent_version` 문구 저장소 없음 | 중간 | 중간 | 정정묶음 Q24-2 (V1의 API 입력 추가 대신 마일스톤 값 동결로 변경) |
| E10 | 프로젝트 지침(`+09:00`) vs PRD API(UTC) | 중간 | 낮음→**높음** | 결정 Q04 |
| E20 | PRD 디렉터리(`quietbridge/` 하위) vs 에이전트 정의(저장소 루트) | 중간 | 낮음→**높음** | 결정 Q18 |
| E11 | `next_check_at` 선택 우선순위 없음 | 중간 | 높음 | 결정 Q12 |
| E12 | DRAFT 1개 제약 하에서 정정·수동 공지 생성 시점과 watermark 규칙 불명 | 중간 | 중간 | 결정 Q25 |
| E13 | PAUSED 중 READY 검수의 승인·반려 가부 불명 | 중간 | 중간 | 결정 Q15 |
| E14 | DRAFT 프로젝트 폐기 경로 없음. `audit_logs`(불변 트리거)가 `projects`를 FK 참조해 물리 삭제도 막힐 수 있음(정적 판단) | 중간 | 높음 | 결정 Q26 |
| E15 | `state_reason` NULL인 닫힌 이슈가 미완료로 집계 | 중간 | 중간 | 결정 Q11 |
| E17 | PDF 재시도의 행 재사용/새 generation 규칙 미명시(규정끼리 모순은 아님) | 낮음(하향) | 낮음 | 정정묶음 Q24-3 |
| E18 | `ai_runs.job_id` FK vs jobs 30일 삭제 — §10.2 1394행이 "작업 최소 참조 행 보존"을 이미 지정, 방식만 미정 | 중간 | 중간 | 정정묶음 Q24-4 |
| E22 | 최초 기준선에도 `change_reason` nonempty 강제, `revision_policy` 기본값 없음 | 낮음 | 중간 | 정정묶음 Q24-5 |
| E23 | milestones만 `expected updated_at`(row_version 없음) | 낮음 | 중간 | 정정묶음 Q24-6 |
| E24 | TX04 "중복 요일 제거"가 요일당 복수 시각을 막음 | 낮음 | 높음 | 정정묶음 Q24-7 |
| E25 | M3 "감정 순화" 결과의 저장·표시 위치 불명 | 낮음 | 중간 | 정정묶음 Q24-8 |
| E28 | `pgcrypto` 불필요(본문에 `digest`·`crypt`·`pgp_*` 사용 없음 재확인) | 낮음 | 높음 | 정정묶음 Q24-9 |
| E29 | `briefing_days` 중복 허용 | 낮음 | 높음 | 정정묶음 Q24-7 |

### B-2. 구현메모 (PRD 범위 안, 승인 불요 — `docs/` 작성 시 반영)

| ID | 타당성 | 구현 규칙 |
|---|---|---|
| E19 | 낮음(동의) | §6.2·§6.3이 `qb_retention` 사전 생성을 필수로 정함. 테스트 DB 준비 절차(픽스처/인프라 마이그레이션)에서 Alembic 업그레이드 **전에** `NOLOGIN` role을 생성한다. 없으면 DELETE 경로에서 "role does not exist"로 실패하므로 기대 오류(불변 예외)와 구분되도록 통합 테스트에 포함. |
| E21 | 낮음(동의) | TX09 자동 철회 시 `review_events.owner_id` = 새 검수를 요청한 Owner, `reason` = 고정 문구 "새 검수 버전 요청으로 자동 철회". |

### B-3. 종결

| ID | 사유 |
|---|---|
| E16 | 오류 아님(VALIDITY 동의). 분모 고정은 D05·§5.1의 의도된 정책. 단 아래 **N01** 참고. |
| E26 | "직급 선택"은 §7.6 `title?`·nullable `signer_title`과 함께 읽으면 **선택 입력(optional)** 의미로 해석된다. 고정 선택지 불요. |
| E27 | 원본 오탈자. 원본은 수정하지 않으므로 기록만 남긴다(동작 영향 없음). |

### B-4. 교차 검증 중 추가 확인 사항

| ID | 위치 | 내용 | 처리 |
|---|---|---|---|
| N01 | §5.1 230행 진행률 | 분모 N은 "삭제 tombstone 포함", 분자 C는 "삭제되지 않은 Issue"만. 원계약 이슈가 GitHub에서 삭제되면 Owner가 해당 항목을 비공개로 돌리기 전까지 100%에 도달하지 못한다(비공개 시 N 감소는 §5.1이 허용). 정책 자체는 의도로 보이므로 **Owner 화면에 "삭제된 원계약 항목 n건" 안내**를 구현메모로 둔다. | 구현메모 |
| N02 | V1 E24·E29 수정 제안 | V1은 "중복 제거·정렬"을 제안했으나 프로젝트 `CLAUDE.md` "값을 조용히 바꾸지 말고 거부하며 사유를 반환"과 충돌. → **중복은 거부(422/400)** 로 수정(Q24-7). | 반영 |

---

## C. 결정 목록 (V2)

권장안대로 진행해도 되면 "권장안대로", 바꿀 항목만 번호로 알려주면 된다. 상태: 유지(V1 그대로) / 보완(조건 추가) / **수정**(권장안 변경) / **신규** / 종결.

### C-1. 개발 환경·설치 (설치는 별도 승인)

현재 PC(2026-12-09 HANDOFF 기록): Python 3.12.13·3.14(uv), uv 0.11.28, Node 24.19, npm 11.17, git 2.55 있음 / Docker, PostgreSQL, Redis, gh CLI 없음.

| ID | 상태 | 결정 사항 | 권장안 |
|---|---|---|---|
| Q01 | 유지 | 로컬 PG16·Redis 구성 | (a) Docker Desktop + compose. 설치 전 별도 확인(Windows 가상화·WSL2 사용 가능 여부 포함, **미확인**) |
| Q02 | 보완 | WeasyPrint 실행 위치 | (a) PDF 렌더러 컨테이너. 대안: WeasyPrint Windows 실행 파일을 별도 프로세스로 호출(VALIDITY [S5]). 운영이 Linux 컨테이너이므로 개발·운영 일치를 위해 (a) |
| Q03 | 유지 | `work/PROJECT.md` 값 | 백엔드 uv(Python 3.12), 프런트 npm / 포트 8000·5173 / DB `quietbridge_dev`, 테스트 `quietbridge_test` |
| Q05 | 유지 | KMS·S3·메일 로컬 대체 | 어댑터 뒤 로컬 대체: KMS=로컬 키 파일 envelope, S3=MinIO, 메일=Mailpit(compose) |
| Q07 | 유지 | 개발용 GitHub App·웹훅 수신 | 사용자가 GitHub App 직접 등록, 웹훅 중계 도구는 S2 직전 재확인 |
| Q17 | 보완 | 첨부 악성코드 스캔 | (b) 개발 중 인터페이스만 → **S6(출시 게이트) 전 실제 스캔 구현과 T16 검증을 필수 조건으로 ROADMAP에 등록** |

### C-2. 범위·일정·구조

| ID | 상태 | 결정 사항 | 권장안 |
|---|---|---|---|
| Q06 | 유지 | 첫 작업 범위 | S1 기반(모노레포·DDL 마이그레이션·OAuth/세션·테넌트 격리 테스트)까지, 단계별 보고·승인. 6주는 목표값 |
| Q18 | 유지(근거 확인) | 디렉터리 구조 | 저장소 루트에 `backend/`·`frontend/`·`infra/`·`tools/`·`docs/` (`quietbridge/` 래퍼 제거, 에이전트 정의와 일치) |
| Q19 | 유지 | git 운영 | 첫 커밋은 `main` 브랜치로, 이후 작업 단위 브랜치, 커밋은 사용자 요청 시에만 |
| Q21 | 유지(근거 보강) | PRD 정정 반영 방식 | 원본 PRD 미수정, 결정은 `DECISIONS.md`, 정정 계약은 `docs/`(00_common → DB → API → 화면), 이후 `docs/` 우선 |
| Q22 | **종결** | `work/` 문서 부재 | 이전 세션에 `HANDOFF`·`ROADMAP`·`TASKS`·`DECISIONS` 생성 완료(파일 존재 확인) |

### C-3. 제품·설계 결정

| ID | 상태 | 관련 | 결정 사항 | 권장안 |
|---|---|---|---|---|
| Q04 | **수정** | E10 | 시간 표기 | DB `timestamptz`. **API 출력은 `+09:00` ISO 8601**(프로젝트 지침 우선, RFC3339 형식 유지). **입력은 오프셋 필수**(오프셋 없는 값은 422 거부, 임의 보정 금지), 다른 오프셋은 같은 시각으로 해석. 검수 스냅샷 해시 정규화(JCS)와 PDF의 UTC 표기는 §5.4대로 UTC `Z` 유지 |
| Q08 | 유지 | E05 | Owner 이메일 | GitHub App 계정 권한 `Email addresses: read` 추가, primary·verified 이메일 저장. 이메일은 연락용, 계정 식별·병합에 쓰지 않음. §4.2 "별도 검증" 경로는 MVP에서 구현하지 않음(verified 이메일 없으면 로그인 거부 + 안내) |
| Q09 | 유지(근거 보강) | E04 | 사용자당 workspace | `UNIQUE(owner_user_id)` — §7.2 "중복 로그인은 기존 사용"의 동시성 보장 수단 |
| Q10 | 유지 | E08 | beta 허용 대상 | `beta_allowlist(github_user_id)` 테이블 + 내부 CLI 등록(§7.7) |
| Q11 | **수정** | E15·E16 | 진행률 산식 | 분모는 **PRD대로 최초 기준선 고정**(V1 ② 철회). 분자: (a) **PRD대로 `state_reason='completed'`만 완료** + 기준선 확정 화면에서 "완료 사유 없음(NULL)으로 닫힌 이슈 n건" 경고 — 권장, 고객에게 완료를 과대 표시하지 않음 / (b) `state_reason='completed' OR state_reason IS NULL`을 완료로 계산(정책 변경) |
| Q12 | 보완 | E11 | `next_check_at` | 집중 중이면 `focus.next_reply_at`, 아니면 다음 정기 슬롯(Q13 휴무 기간 안의 슬롯은 건너뜀), 둘 다 없으면 null +"확인 예정 시간 미설정". `next_reply_at`이 지났으면 §5.2 경과 문구 표시 |
| Q13 | **수정** | E07 | 휴무 기간 | §5.2 범위 유지(축소하지 않음): `projects`에 단일 휴무 기간(`away_starts_at`, `away_ends_at`, 둘 다 NULL 또는 둘 다 값) + 기존 `response_notice`. 기간 중 슬롯은 다음 확인 시각 계산에서 제외, 포털에 공지 표시. T08 "휴일 안내"는 이 기간·공지로 검증. (대안: `response_notice`만 — 범위 축소이므로 선택 시 명시 승인) |
| Q14 | 유지(근거 보정) | E01 | OTP 재전송 | 용어 분리 명문화: **발송 작업 재시도** = 같은 challenge·암호문 삭제 전까지만 / **사용자 재발송** = 새 challenge 발급 + 이전 challenge revoke, 60초 간격·시간당 3회 한도 공유(§4.2) |
| Q15 | **수정** | E13 | PAUSED 중 검수 | **PRD대로**: PAUSED에서는 승인·반려·APPROVE OTP 발급 불가(409 `STATE_CONFLICT`, 안내 문구), READY 버전은 유지되어 RESUME 후 계속 진행. 조회·기존 증빙 다운로드는 허용(§7.6). (대안: PAUSED에서도 승인·반려 허용 — 정책 변경) |
| Q16 | **수정** | E03 | GitHub 연결 상태 | DDL enum 유지. 의미 재정의: `STALE` = **권한 재검증 필요**(설치 일시정지·repo 접근 불가 등 권한 이벤트로만 전이), 30분 동기화 지연은 `last_sync_at`으로 계산하는 **표시 전용 플래그**(쓰기 차단 안 함). GitHub 쓰기는 `CONNECTED`일 때만 허용(PENDING·STALE·REVOKED 차단, §4.3 유지), 워커는 쓰기 직전 재검증(§5.1) |
| Q20 | 유지 | §8.1 | 운영 공급자 | 개발 중 LLM mock + 수동 모드, 실제 공급자·키는 PoC 시점 결정, LLM 후보 우선순위는 사용자 지정 |
| Q23 | **신규** | E02 | 첨부 정리 권한 | 별도 `NOLOGIN` role `qb_cleanup` 추가: `assets.kind='ATTACHMENT'`이고 **어떤 도메인에서도 참조되지 않은** READY 행만 삭제 허용(트리거 분기). SIGNATURE·PDF와 증빙 테이블 삭제는 `qb_retention`만. 정리 worker는 `qb_cleanup` 계정으로 실행 |
| Q24 | **신규** | 아래 표 | 설계 정정 일괄 승인 | 아래 Q24-1~9를 `docs/` 정정 계약에 반영 |
| Q25 | **신규** | E12 | 브리핑 초안 1개 제약 | **PRD 제약 유지**(DRAFT 최대 1개). 규칙 명문화: 수동 공지(`mode=manual`)는 일반 브리핑과 같은 기간 규칙으로 발행되어 **watermark 전진**, 정정 브리핑(`correction_of` 지정)은 **watermark 불변**. 열린 초안이 있으면 정정·수동 공지 생성은 409로 거부하고 "기존 초안을 발행 또는 폐기" 안내. (대안: 정정·공지를 별도 kind로 분리하고 DRAFT 제약을 정기 브리핑에만 적용 — DDL 변경 큼) |
| Q26 | **신규** | E14 | DRAFT 프로젝트 폐기 | 상태 `DISCARDED` 추가(`DRAFT → DISCARDED`만, 종단·읽기 불가·목록 제외, `completed_at` NULL 유지). 물리 삭제는 `audit_logs` 불변 FK와 충돌하므로 쓰지 않음. API `POST P/discard`(DRAFT만) |

#### Q24 설계 정정 묶음 (일괄 승인 대상)

| 번호 | 관련 | 정정 내용 |
|---|---|---|
| Q24-1 | E06 | `webhook_inbox`는 수신 기록(QUEUED → PROCESSED/DEAD)만, 처리는 `jobs`(dedupe_key=`webhook:{delivery_id}`)로 위임해 lease·attempt·fencing을 공통 규약(§3.3-2)으로 처리. inbox의 `RUNNING` 값 제거 |
| Q24-2 | E09 | 검수 요청 API 입력은 PRD대로 두고, 동결 시 해당 마일스톤의 `client_title`·`client_description`을 스냅샷에 복사. 동의 문구는 코드 상수(`consent_version` → 문구 2개)로 관리하고 **전문을 스냅샷에 동결**. 미등록 `consent_version`은 422 |
| Q24-3 | E17 | FAILED 재시도 = 같은 행 `FAILED → PENDING`, `generation` 불변. 새 `generation` 행은 READY 이후 무결성 사고 재생성에만 사용(`uq_pdf_inflight`로 동시 1건) |
| Q24-4 | E18 | §10.2 1394행대로 `ai_runs`가 참조하는 `jobs` 행은 1년간 최소 행(payload 비움)으로 보존, 미참조 성공 작업만 30일 삭제 |
| Q24-5 | E22 | 최초 기준선 DRAFT 생성 시 서버가 `change_reason`="최초 계약 기준선", `revision_policy`=""로 설정. Owner는 확정 전 수정 가능 |
| Q24-6 | E23 | `milestones`에 `row_version` 추가, PATCH도 `expected_version`으로 통일(마이그레이션 미적용 상태라 최초 DDL에 반영) |
| Q24-7 | E24·E29 | TX04는 "(요일, 시각) 중복 **거부**", `briefing_days` 중복도 **거부**(값 보정 금지, 프로젝트 데이터 원칙) |
| Q24-8 | E25 | "감정 순화" 결과 = TRIAGE `public_summary`(고객용)와 항목 `summary`(내부)로 정의. 감정 점수 필드는 만들지 않음 |
| Q24-9 | E28 | `CREATE EXTENSION pgcrypto` 제거(PG16 코어 `gen_random_uuid()` 사용) |

### C-4. 출시 전까지 미뤄도 되는 항목(참고, V1과 같음)

법률 검토(개인정보 국외 이전·전자서명법), 증빙 보존기간(3년 제안), 처리방침, KPI·AI 예산·SLO 수치 — PRD 초기 제안값을 쓰고 출시 게이트 전 확정.

---

## D. V1 대비 변경 요약

| 항목 | V1 | V2 |
|---|---|---|
| 오류 | 29건(높음 6·중간 14·낮음 9) | 조치 필요 24건(결정 14·정정묶음 10 — E24·E29는 Q24-7로 합침) · 구현메모 2건(E19·E21) · 종결 3건(E16·E26·E27) + 추가 확인 N01·N02 |
| 결정 요청 | Q01~Q22 | Q01~Q26(종결 1: Q22, 수정 5: Q04·Q11·Q13·Q15·Q16, Q14 근거 보정, 보완 3: Q02·Q12·Q17, 신규 4: Q23~Q26) |
| 주요 철회 | — | Q11 ②(분모 변경), E24·E29의 "중복 제거" 제안, Q15 승인 허용, Q16 "REVOKED만 차단" |
