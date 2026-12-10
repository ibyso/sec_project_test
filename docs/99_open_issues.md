# 미결 통합 목록 (T0-04)

> 상태: 초안 v1 (2026-12-10, T0-04) · 각 docs 파일의 `(OI-nnn)` 표기는 이 표의 ID를 가리킨다. 결정되면 해당 docs 파일에 날짜가 붙은 새 절로 반영하고 이 표의 행에 결정 ID(D-xxx)를 적는다.
> 작성: qa-docs (2026-12-10, S0-2 T0-04 정합성 검증) · 원본: `saas_prd_and_architecture_v2_updated.md`
> 수집 범위: 00 §9, 01 §6, 02 §9, 10/20/30/40/50/60/70/90 §6, 80 §5, 95 §8 (중복 병합). 각 문서의 "반영 확인(문제 없음)" 기록(10 §6-21, 20 §6-14, 30 §6-14, 40 U-20, 50 §6-16, 60 F-15, 70 A-15, 90 §6-12, 95 §8-2·8-8·8-10)은 미결이 아니므로 제외했다.
> 분류: ① PRD 내부 모순 ② 값·코드 미정 ③ 외부 확인/결정 필요 ④ 단순 표기 불일치
> 영향 단계: PRD는 S번호와 Week의 대응을 정하지 않았다(95 §8-5). 이 표는 S1=Week1(기반·DDL·OAuth/세션·테넌트), S2=Week2(GitHub·프로젝트·포털 토큰·기준선·집중), S3=Week3(브리핑), S4=Week4(요청·스코프·Issue), S5=Week5(검수·OTP·PDF), S6=Week6(통합 QA·보안·복구·출시)로 가정한다. `—`는 구현 영향 없음(문서 정리만).

## 사용자 결정이 필요한 항목 요약 (설계 방향이 갈리는 것)

| ID | 결정할 것 | 선택지(예) | 영향 |
|---|---|---|---|
| OI-001 | PRD에 코드명이 없는 오류의 처리 원칙 | (a) §7.1 기존 코드로만 매핑 (b) 신규 코드 추가 허용 | S1 전 단계 |
| OI-002 | 활성 1개 제약이 DRAFT 생성까지 막는지, 같은 repo DRAFT 중복 허용 여부 | (a) 활성화 시점만 제한 (b) 생성 시점부터 제한 | S2 |
| OI-003 | 연결 상태의 기준 컬럼 | `projects.connection_status` vs `github_installations.status` vs 동기화 규칙 | S2 |
| OI-004 | 기준선 PATCH의 ETag 산출 기준(컬럼 없음) | (a) 내용 해시 (b) DDL에 revision 컬럼 추가(새 마이그레이션) | S2 |
| OI-005 | 수정 원장 delta 0 행 기록 여부 | (a) 결정마다 행(0 포함) (b) 변화 있을 때만 | S4 |
| OI-006 | 승인 직후 10분 DOWNLOAD grant(선택 사항) 구현 여부와 TX11 예외 | (a) 구현 (b) 미구현(항상 DOWNLOAD OTP) | S5 |
| OI-007 | STAGED/FAILED asset 삭제 주체 role | (a) 일반 앱 role (b) qb_cleanup 권한 확장(트리거 변경) | S1·S4 |
| OI-008 | audit_logs 90일 파기 주체·보안 로그/증빙 audit 구분 | (a) qb_retention 정기 파기 (b) 별도 저장소 | S1·S6 |
| OI-009 | 공개 mutation·Owner API rate limit 값과 접수·업로드 카운터 공유 여부 | 수치 신규 지정 필요 | S1·S4 |
| OI-010 | OTP "시간당 3회/프로젝트·이메일·IP"가 축별인지 합산인지 | (a) 축별 각 3회 (b) 합산 3회 | S5 |
| OI-011 | 진행률 분모에서 마일스톤 없는(NULL) 공개 Issue·삭제된 마일스톤 처리 | 포함/제외 | S2 |
| OI-012 | 브리핑 수동 공지·'변경 없음' 저장 방식(컬럼 없음) | (a) 기존 컬럼 활용 (b) DDL 추가 | S3 |
| OI-013 | TRIAGE/INTAKE AI 출력 저장 위치·AI 상태 컬럼 | (a) `ai_proposal` jsonb 등 기존 컬럼 (b) DDL 추가 | S4 |
| OI-014 | Issue 생성 허용 verdict("IN_SCOPE만 기본")의 예외 범위 | NEEDS_CLARIFICATION 허용 여부 등 | S4 |
| OI-015 | PAUSED(및 COMPLETED/ARCHIVED)에서 Owner 쓰기 허용 범위 | 판정·Issue·close·링크 회전 각각 허용/거부 | S2·S4 |
| OI-016 | 동의 문구(consent_version) 확정 문안 | PRD는 예시만 제시, 법률 검토 필요 | S5 |
| OI-017 | 메일 공급자·LLM 공급자/모델/리전 | PoC 후 결정 | S1·S3 |
| OI-018 | Docker Desktop 설치·WSL2 가용성 | 설치 승인 필요 | S1 |
| OI-019 | 개발용 웹훅 중계 도구 | S2 직전 재확인 | S2 |
| OI-020 | 악성코드 스캔 도구·인터페이스 | 제품 선택(외부) | S4·S6 |
| OI-021 | 폰트 선택(Newsreader/Instrument Serif)·라이선스, accent 대비 | 선택·라이선스 확인 | S1 |
| OI-022 | legal hold 기록·별도 제한 감사 저장소 실체 | 저장 위치 결정 | S6 |
| OI-023 | 보존표(초기 제안)를 구현 기준값으로 쓸지 | 법률 검토 전 잠정 적용 여부 | S6 |
| OI-024 | 법률 검토(개인정보·전자서명·처리방침) | 외부 자문 | S6 |

## 전체 목록

| ID | 분류 | 내용 | PRD 근거 줄 | 관련 docs | 영향 단계 | 사용자 결정 필요 |
|---|---|---|---|---|---|---|
| OI-001 | ② | 오류 처리 원칙: PRD에 코드명 없이 HTTP만 있거나 아예 없는 오류(아래 OI-025~OI-036)를 §7.1 기존 코드로 매핑할지 신규 코드를 추가할지 | L1129~L1148 | 00 §6·§9.2, 10 §6, 20 §6-11, 30 §6-8, 40 U-06, 50 §6, 60 F-10 | S1 | 예 |
| OI-002 | ① | "새 활성 프로젝트 생성은 이전 프로젝트 종료/보관 후 가능"이 DRAFT 생성까지 막는지 불명확(부분 UNIQUE는 ACTIVE/PAUSED만). 같은 repo DRAFT 중복 허용 여부, `LIMIT_ACTIVE_PROJECT` 반환 엔드포인트 미표기 | L71, L462~L465, L1143, L1164 | 00 §9.2-24, 20 §6-4 | S2 | 예 |
| OI-003 | ① | 연결 상태 enum이 `projects.connection_status`와 `github_installations.status` 두 곳에 있음. 쓰기 허용 판정 기준·동기화 방법 미정 | L201, L426, L441 | 20 §6-1 | S2 | 예 |
| OI-004 | ① | `PATCH P/baselines/{bid}`는 "예상 revision(ETag)"를 요구하나 `baselines`에 revision/row_version 컬럼 없음 | L1178, L570~L586 | 20 §6-2 | S2 | 예 |
| OI-005 | ① | 수정 원장: 본문 "delta +1/-1" vs DDL `delta IN (-1,0,1)` vs TX07 "delta=새 units−직전 units". 변화 없는 정정의 0 행 기록 여부 | L285, L753~L754, L1114 | 40 U-01, 02 §9-9 | S4 | 예 |
| OI-006 | ① | TX11은 DOWNLOAD purpose challenge를 요구하나 L1271은 승인 직후 APPROVE challenge 기반 10분 grant를 허용하고 "TX11에 이 예외 적용"이라 함(TX11 표에 미반영). 해당 기능은 "할 수 있다"로 선택 사항 | L1118, L1271 | 02 §9-8, 50 §6-11 | S5 | 예 |
| OI-007 | ① | `qb_cleanup` DELETE는 READY ATTACHMENT만 허용되어 STAGED/FAILED 행 정리 주체 role이 없음("실패·중단 파일 24h 내 정리", 미완료 접수 첨부 정리). FAILED 전이 조건·정리 시점도 미정 | L164, L1045~L1053, L1425 | 02 §9-4, 60 F-13 | S1, S4 | 예 |
| OI-008 | ① | `audit_logs`는 불변 트리거로 `qb_retention`만 DELETE 가능한데 "보안 로그 90일" 일상 파기 주체와 "보안 로그/증빙 관련 audit" 구분 컬럼이 없음 | L1004, L1009, L1429 | 02 §9-5, 90 §6-6 | S1, S6 | 예 |
| OI-009 | ② | Public GET 외 공개 mutation(exchange·claim·submit·signature·OTP 외)·Owner API rate limit 값 없음. "접수·업로드" 카운터 공유 여부, Redis 장애 시 "edge 제한" 구성 미정 | L1330~L1331, L1338 | 00 §9.2-21·23, 10 §6-12, 60 F-12 | S1, S4 | 예 |
| OI-010 | ① | OTP 재발송 "시간당 3회/프로젝트·이메일·IP"(L194)와 "프로젝트/이메일/IP 합산"(L1336)의 의미(축별 각 3회인지 합산인지) | L194, L1336 | 10 §6-19 | S5 | 예 |
| OI-011 | ② | 진행률 분모 "공개 마일스톤 조건 충족"에서 milestone_id NULL 공개 Issue 포함 여부, 마일스톤 tombstone 시 처리. 후속 기준선에서 제거된 원계약 항목은 v1 고정으로 해석 | L241 | 20 §6-5·6-6 | S2 | 예 |
| OI-012 | ① | 수동 공지(`mode=manual`)·빈 기간 '변경 없음'을 저장할 컬럼이 `briefings`에 없음 | L252, L602~L622 | 30 §6-1 | S3 | 예 |
| OI-013 | ① | TRIAGE 출력(verdict·evidence_item_ids·reason·effort_hint·reply_accept·reply_out_of_scope)과 INTAKE 출력(category·is_clear_enough) 저장 위치, Owner GET "AI 상태" 산출 컬럼 없음 | L677~L692, L723, L1212, L1321~L1322 | 40 U-09, 70 A-06·A-08 | S4 | 예 |
| OI-014 | ② | Issue 생성 "IN_SCOPE만 기본 허용"의 예외 범위, NEEDS_CLARIFICATION 항목 Issue 생성 가능 여부 | L287 | 40 U-14 | S4 | 예 |
| OI-015 | ② | PAUSED에서 Owner 판정·Issue 생성·항목 close 허용 여부(L200은 "Owner 기존 회신/철회만"), PAUSED/COMPLETED/ARCHIVED에서 포털 링크 copy/rotate/revoke 허용 여부, 보존 종료 시 차단 주체 | L192, L200, L1247 | 40 U-18, 10 §6-13 | S2, S4 | 예 |
| OI-016 | ③ | `consent_version`별 필수 동의 문구 2개의 확정 문안 없음(L309는 "예"). 법적 문구 검토 필요 | L307, L309, L1236 | 50 §6-2 | S5 | 예 |
| OI-017 | ③ | 트랜잭션 이메일 공급자 미선정, LLM 공급자·모델·리전·데이터 처리 계약 미정(토크나이저·단가도 종속) | L104, L1311, L1613, L1615 | 01 §6-2, 70 A-14 | S1, S3 | 예 |
| OI-018 | ③ | Docker Desktop 설치 별도 승인 필요, Windows 가상화·WSL2 가용성 미확인 | L153 | 01 §6-3 | S1 | 예 |
| OI-019 | ③ | 개발용 웹훅 중계 도구 미정(S2 직전 재확인) | L155 | 01 §6-4 | S2 | 예 |
| OI-020 | ③ | 악성코드 스캔 인터페이스(동기/비동기)·스캔 대기 상태 표현 미정(`assets.status`에 스캔 중 상태 없음), 실제 스캐너 선정 | L658, L1335, L1444 | 60 F-06 | S4, S6 | 예 |
| OI-021 | ③ | `--accent-calm` 사용 조건(작은 본문 대비 확인), Newsreader/Instrument Serif 선택 및 폰트 라이선스 확인 | L1385, L1390 | 80 §5-6·5-7 | S1 | 예 |
| OI-022 | ① | legal hold "범위·기한 기록" 저장 테이블, "별도 제한 감사 저장소" 실체 없음 | L1427, L1433 | 90 §6-5 | S6 | 예 |
| OI-023 | ③ | 보존표 전체가 "초기 정책 제안, 법률/계약 검토 후 확정"으로 구현 기준값 채택 여부 미정 | L1418, L1618 | 90 §6-8 | S6 | 예 |
| OI-024 | ③ | 개인정보보호법·전자서명법 검토, 처리방침·위탁 목록은 PRD 외부 작업 | L1416, L1616 | 90 §6-11 | S6 | 예 |
| OI-025 | ① | 오류 형식 예시 코드 `REVIEW_VERSION_CONFLICT`가 §7.1 표에 없고 HTTP·적용 조건(hash/expected_hash 불일치)·`VERSION_CONFLICT`와의 관계 미정 | L1134, L1143, L1239 | 00 §9.2-1, 50 §6-3 | S5 | 아니오 |
| OI-026 | ① | 400 `INVALID_INPUT`과 422 `VALIDATION_ERROR` 구분 기준 없음. `briefing_days` 중복 "422/400", 오프셋 없는 시각 422의 코드명, 집중 입력 검증 실패 코드 | L1123, L1129, L1139, L1146 | 00 §9.2-2·3, 20 §6-12, 30 §6-8 | S1 | 아니오 |
| OI-027 | ② | 409 계열 코드명 미정: 열린 초안 시 수동·정정 생성, 다른 승인 제출, PDF pending/failed 조회, 진행 중 PDF 재시도, 종결 버전 철회·승인·반려, 동시 승인 패자, DRAFT 기준선 중복, 확정 기준선 PATCH, 기준선 확정 한도 위반, 초기 sync 전 activate, OPEN 아닌 항목 PATCH/DELETE, close 조건 미충족, 비ACTIVE intake/검수 요청, verdict 위반 Issue 요청, Issue kind 위반, CONNECTED 아님 쓰기 | L252, L285, L310, L889, L1110, L1195, L1217~L1225, L1242~L1243, L1247 | 00 §9.2-4·6·7, 20 §6-10·6-11, 30 §6-8, 40 U-06, 50 §6-5·6-6·6-7 | S2~S5 | 아니오 |
| OI-028 | ② | OTP 만료·5회 초과·재사용 오류 코드(INVALID_OTP만 존재), 재발송 한도 초과 시 `RATE_LIMITED` 사용 여부(50·90 초안은 429로 기술, 00은 미정) | L194, L1139, L1336 | 00 §9.2-10, 50 §3.1, 90 §5 18-6 | S5 | 아니오 |
| OI-029 | ② | "익명 비밀 불일치는 동일 일반 오류"의 구체 HTTP·코드(exchange, claim) | L1144, L1251, L1258 | 00 §9.2-11, 10 §6-12 | S1, S4 | 아니오 |
| OI-030 | ① | `AI_BUDGET_EXCEEDED`(429)를 동기 반환하는 엔드포인트 미정(접수는 AI 한도로 막지 않고 generate-draft는 수동 draft 반환). 40 초안은 retry-analysis에 429를 기재 | L1147, L1204, L1338 | 00 §9.2-12, 70 A-13, 40 §3.1 | S3, S4 | 아니오 |
| OI-031 | ② | 업로드 거부 매핑: magic byte 불일치·20MP 초과·프로젝트 총 100MiB 초과가 413/415/기타 중 무엇인지(60 초안 T16은 415로 기술). 서명 PNG 1MiB가 §8.3에 없고 "서명/PDF 별도 용량" 값·20MP 적용 여부 미정 | L309, L1145, L1335 | 00 §9.2-13·22, 50 §6-15, 60 F-14 | S4, S5 | 아니오 |
| OI-032 | ② | DB 예외(ERRCODE 23514, 기타 P0001)·role 부재 오류의 API 변환, `jobs.error_code`·`issue_operations.last_error_code`·`pdf_artifacts.last_error_code` 값 목록 | L778, L881, L923, L1005 | 00 §9.2-14·15 | S1 | 아니오 |
| OI-033 | ② | 웹훅 401·503·body 2MiB 초과의 코드명과 응답 body, Redis 장애 503 코드(`PROVIDER_UNAVAILABLE` 여부), KMS unavailable 시 copy/rotate 코드, 로그인 거부(검증 이메일 없음·beta 미허용)의 HTTP·코드·리다이렉트 | L186, L190, L1277, L1338, L1408 | 00 §9.2-8·9, 10 §6-2·6-11, 60 F-10 | S1, S2 | 아니오 |
| OI-034 | ② | `retryable` 결정 규칙, `request_id` 생성·전파 방식 | L1134 | 00 §9.2-16 | S1 | 아니오 |
| OI-035 | ② | `APPROVER_REQUIRED`(403) 적용 조건 | L1141 | 50 §6-4 | S5 | 아니오 |
| OI-036 | ② | `Idempotency-Key` 누락 시 응답, OAuth callback·웹훅·exchange·logout 적용 여부 | L212, L1129 | 00 §9.2-17 | S1 | 아니오 |
| OI-037 | ① | 동시성 검증 수단이 `expected_version`·If-Match·ETag·`expected_revision`·`expected_hash`로 혼재, 헤더/본문 통일 규칙 없음 | L212, L1129, L1178, L1197, L1239 | 00 §9.2-18 | S1 | 아니오 |
| OI-038 | ② | `idempotency_records.scope_key` 형식, `operation` 값 목록, `expires_at`(24h) 기본값 | L953, L1123 | 00 §9.2-19 | S1 | 아니오 |
| OI-039 | ② | 페이지네이션 파라미터명(cursor·limit), 202 응답 body(`job_id` vs 상태 URL 필드명) | L1129 | 00 §9.2-20, 90 §3.2 | S1 | 아니오 |
| OI-040 | ① | `row_version` 규칙 vs `workspaces`에 row_version 없음·PATCH `W`에 expected_version 입력 없음. 동시성 제어 방식 | L389~L396, L1123, L1160 | 02 §9-11, 10 §6-8 | S1 | 아니오 |
| OI-041 | ① | ERD에 43개 중 20개만 표기(23개 누락). DDL 기준으로 볼지 | L344~L367, L377~L986 | 02 §9-1 | — | 아니오 |
| OI-042 | ① | 복합 FK 원칙 vs `otp_mail_secrets.challenge_id`·`ai_runs.job_id` 단일 FK, `jobs.project_id` NULL 허용. 서비스 검증으로 보완 | L369, L914, L930, L938, L1120 | 02 §9-2, 50 §6-12 | S1 | 아니오 |
| OI-043 | ① | `forbid_evidence_mutation`만 SQLSTATE 23514 지정, 나머지 보호 함수는 기본 P0001 — "role 부재 오류와 불변 예외 구분" 테스트 기준 불일치 | L1005, L1017, L1021, L1036, L1052, L1056, L1071, L1096, L1104 | 02 §9-3 | S1 | 아니오 |
| OI-044 | ② | 테이블별 GRANT 목록(불변 테이블 범위: trigger 대상 9개 + review_versions·pdf_artifacts 포함 여부), `qb_cleanup` 구체 권한 | L1000, L1008~L1009, L1104 | 02 §9-6·9-10 | S1 | 아니오 |
| OI-045 | ② | Alembic revision 분할·순서·downgrade 범위, role 사전 생성 스크립트 위치 | L1001, L1620 | 02 §9-7 | S1 | 아니오 |
| OI-046 | ③ | 작성 계약 해석: 다중 테이블 `DO $$` trigger 루프는 02 §4, `ALTER TABLE assets ... fk_asset_review`(L805)는 60 소유로 배치함 — head_agent 확인 | L805, L991~L996, L1007~L1012 | 02 §9-12, 50 §6-1 | — | 아니오 |
| OI-047 | ① | D10·MVP-02의 "핵심 4루프"가 M0~M5 중 어느 4개인지 정의 없음 | L28, L57~L64, L1591 | 00 §9.1, 01 §6-1 | — | 아니오 |
| OI-048 | ④ | D05 적용 위치 "§5.2" vs 산식 본문 §5.1 L241(§13 BRIEF-03은 §5.1로 일치) | L23, L241, L1568 | 00 §9.1, 20 §6-13 | — | 아니오 |
| OI-049 | ③ | PRD 외부 문서 미열람: `PRD_REVIEW_V2.md`, `work/DECISIONS.md`, `saas_prd_and_architecture.md`, `QuietBridge_1차_설계_검수.xlsx`, `work/PROJECT.md` | L3, L5, L11, L151, L154, L1603~L1605 | 00 §9.2-25, 01 §6-9, 20 §6-15, 30 §6-15, 95 §8-1 | — | 아니오 |
| OI-050 | ① | 구성도에 API→GitHub(설치·로그인 callback 조회), API→KMS 경로 없음 | L106~L124, L186, L190, L221 | 01 §6-5 | — | 아니오 |
| OI-051 | ② | `api/v1/` 모듈 목록에 portal·milestones/signoffs·audit·jobs·health·me 미표기, `workers/`에 INTAKE 질문·qb_cleanup 정리 worker 미표기 | L136~L140, L1321, L1425, L1433 | 01 §6-6·6-7 | S1 | 아니오 |
| OI-052 | ③ | "첫 커밋은 main" 저장소 상태(설계 계약 아님) | L156 | 01 §6-8 | — | 아니오 |
| OI-053 | ② | 모듈 간 의존 방향·공개 인터페이스 규칙 없음 | L83 | 01 §6-10 | S1 | 아니오 |
| OI-054 | ② | 로그인·랜딩 화면 경로가 §9.1 표에 없음(흐름도 노드만) | L1346, L1363~L1376 | 10 §6-1, 80 §5-1 | S1 | 아니오 |
| OI-055 | ② | `/auth/github/login` 입력(복귀 경로 등), state 브라우저 바인딩 수단(`browser_binding_hash`) | L186, L410, L1156 | 10 §6-3 | S1 | 아니오 |
| OI-056 | ① | "CSRF 토큰(세션 바인딩)" 저장 컬럼 없음, 생성·검증 방식 미정 | L186, L192, L397~L406, L481~L493 | 10 §6-4 | S1 | 아니오 |
| OI-057 | ② | 개발자·포털 쿠키 이름 | L192 | 10 §6-5 | S1 | 아니오 |
| OI-058 | ② | 세션 `expires_at`이 absolute인지, idle 판정을 `last_seen_at`으로 하는지, 갱신 주기 | L186, L192, L403, L488 | 10 §6-6 | S1 | 아니오 |
| OI-059 | ② | `/app/me`의 "beta 한도" 의미·응답 필드명 | L1159 | 10 §6-7 | S1 | 아니오 |
| OI-060 | ① | 토큰 90일 만료 vs `uq_portal_current`(revoked_at만 봄): 만료됐지만 폐기 안 된 token이 현재 token으로 남음. 재발급 경로(rotate 여부) | L192, L480, L1182~L1183 | 10 §6-9 | S2 | 아니오 |
| OI-061 | ② | `token_prefix`(≤12자)에 비밀 몇 글자를 넣는지 | L190, L472 | 10 §6-10 | S2 | 아니오 |
| OI-062 | ④ | "GitHub App의 primary·verified 이메일" 조회 주체 문구 모호(사용자 토큰 + `Email addresses: read`로 해석) | L186, L220 | 10 §6-14 | S1 | 아니오 |
| OI-063 | ② | GitHub 프로필 이름이 비었을 때 `users.name` 값 출처, 재로그인 시 email·name 갱신 여부 | L381 | 10 §6-15 | S1 | 아니오 |
| OI-064 | ① | `users.disabled_at`의 로그인 거부·세션 철회 규칙이 본문에 없음 | L382, L1433 | 10 §6-16 | S1 | 아니오 |
| OI-065 | ① | user access token "보관 필요 시 KMS 암호화"이나 보관 컬럼 없음(보관하지 않는 것으로 볼지) | L186, L377~L419 | 10 §6-17 | S1 | 아니오 |
| OI-066 | ② | `beta_allowlist`에서 제거된 사용자의 기존 dev session 처리 | L1281 | 10 §6-18 | S1 | 아니오 |
| OI-067 | ② | 포털 페이지 GET의 "공용 OG 문구" 내용 | L188 | 10 §6-20 | S2 | 아니오 |
| OI-068 | ① | "→ REVOKED; 재검증 후 CONNECTED"에서 REVOKED→CONNECTED 허용 여부와 reconnect의 관계(20 초안은 허용으로 기술) | L201, L234, L1172 | 20 §6-3 | S2 | 아니오 |
| OI-069 | ① | GET Q 설명(공개 브랜딩·response_notice·last_sync)과 §7.8 DTO 예시 필드 불일치. `progress.as_of` 의미, progress=null 시 stale/as_of 표기 | L1253, L1285~L1295, L1305 | 20 §6-7·6-8 | S2 | 아니오 |
| OI-070 | ② | `github_item_events.event_kind` 값 목록, `safe_state` 구조, `item_version`과 `github_items.row_version` 관계 | L558~L568 | 20 §6-9 | S2 | 아니오 |
| OI-071 | ② | GET P "unread count"·"링크 prefix" 응답 필드명 | L1166 | 20 §6-16 | S2 | 아니오 |
| OI-072 | ② | watermark는 파생값으로 해석. 철회된 PUBLISHED가 watermark 계산에 포함되는지 | L252, L254 | 30 §6-2 | S3 | 아니오 |
| OI-073 | ② | 정정 브리핑의 period 산정, 원본 상태 조건(철회 포함 여부), 정정의 정정 허용 여부 | L254 | 30 §6-3 | S3 | 아니오 |
| OI-074 | ① | 초안 PATCH 편집 시 revision 증가 여부(재생성 시만 증가로 명시, PATCH는 expected_revision 요구) | L252, L253, L1197 | 30 §6-4 | S3 | 아니오 |
| OI-075 | ② | 새 집중 시작 시 이전 세션 종료를 `ended_early_at`으로 기록하는지 `ends_at` 변경인지 | L247 | 30 §6-5 | S2 | 아니오 |
| OI-076 | ① | next_reply_at "미래 시각"(L247) vs DDL `next_reply_at>=starts_at` — 서버 검증 기준 차이 | L247, L511 | 30 §6-6 | S2 | 아니오 |
| OI-077 | ② | next_reply_at이 휴무 기간 안일 때, 경과 후에도 next_reply_at 유지인지 | L248 | 30 §6-7 | S2 | 아니오 |
| OI-078 | ② | `GET Q/briefings/{bid}`에서 철회된 발행본 단건 조회 차단 여부, 공개 DTO 필드 집합 | L254, L1255 | 30 §6-9 | S3 | 아니오 |
| OI-079 | ② | PAUSED/COMPLETED에서 스케줄러가 초안을 생성하는지 | L200, L252 | 30 §6-10 | S3 | 아니오 |
| OI-080 | ② | "00시 예정은 전날 23시" 초안의 job key 기준(예정 시각으로 해석) | L252 | 30 §6-11 | S3 | 아니오 |
| OI-081 | ② | `staging_url_snapshot`을 `projects.staging_url`에서 복사하는 시점 | L254, L449, L612 | 30 §6-13 | S3 | 아니오 |
| OI-082 | ④ | API/DB 필드명 불일치: `due_text` vs `requested_due_text`, 슬롯 `time` vs `local_time`, 승인 `title?` vs `signer_title` | L497, L721, L846, L1191, L1216, L1265, L1322 | 40 U-02, 30 §6-12, 50 §6-9 | S2, S4, S5 | 아니오 |
| OI-083 | ② | `intake_question_status` 전이 조건과 `question_status` 대응, 15초 timeout 후 "고정 질문" 템플릿과 상태값 | L282~L283, L682, L1257, L1321 | 40 U-03, 70 A-07 | S4 | 아니오 |
| OI-084 | ① | 공개 요청 DTO 예시에 접수 질문 필드 없음(L1259는 포함), `summary`=`public_summary` 여부, NULL 시 "기본 접수 상태" 형식 | L683, L1259, L1297~L1303, L1324 | 40 U-04 | S4 | 아니오 |
| OI-085 | ① | 공개 status에서 회신 있는 CLOSED 요청의 REPLIED/CLOSED 우선순위 | L1305 | 40 U-05 | S4 | 아니오 |
| OI-086 | ② | claim body secret 필드명, resolve 입력 필드명, marker 정확한 형식, "2건 이상 운영자 경보" 수단 | L287, L1223, L1258 | 40 U-07·U-15 | S4 | 아니오 |
| OI-087 | ① | `request_messages`에 발행 여부/시각 컬럼 없음 — "명시 발행"과 공개 DTO `published_at`이 행 생성·`created_at`인지 | L286, L758~L767, L1219, L1301 | 40 U-08 | S4 | 아니오 |
| OI-088 | ② | SUBMITTED→TRIAGING 전이 시점, ANALYSIS_FAILED→PENDING_REVIEW 트리거 | L205, L284, L297 | 40 U-10 | S4 | 아니오 |
| OI-089 | ② | `retry-analysis`가 기존 OPEN AI 항목을 교체하는지 추가하는지 | L1214 | 40 U-11 | S4 | 아니오 |
| OI-090 | ② | 24h EXPIRED 전이 수행 주체, 취소·만료 시 `receipt_revoked_at` 설정 여부 | L193, L283, L685 | 40 U-12 | S4 | 아니오 |
| OI-091 | ① | 요청 CLOSED가 자동 전이(L288)인지 Owner 명시 호출(L1225)인지 | L288, L1225 | 40 U-13 | S4 | 아니오 |
| OI-092 | ① | `issue_operations`에 lease 컬럼 없음 — TX08 lease fencing을 jobs의 lease_token으로 수행하는지 | L768~L784, L1115 | 40 U-16 | S4 | 아니오 |
| OI-093 | ② | Owner 수동 접수 201 응답에 receipt URL 포함 여부 | L282, L1211 | 40 U-17 | S4 | 아니오 |
| OI-094 | ② | 프로젝트 종료(TX14) 시 INTAKING 요청·미확정 작업 "정리" 방식 | L200, L1121 | 40 U-19 | S2, S4 | 아니오 |
| OI-095 | ② | snapshot JSON 스키마(필드명), `sort_index` 출처(컬럼 없음), JCS 라이브러리·test vector | L307~L308, L1609 | 50 §6-8 | S5 | 아니오 |
| OI-096 | ② | "직급 선택" 선택지 목록 | L309 | 50 §6-9 | S5 | 아니오 |
| OI-097 | ② | 무결성 사고로 READY generation이 여럿일 때 반환할 artifact | L313, L1243, L1269 | 50 §6-10 | S5 | 아니오 |
| OI-098 | ① | `download_grants` challenge FK가 `(project_id,challenge_id)`만 참조 — review·signoff 일치는 TX11 서비스 검증 의존 | L890~L900, L1118 | 50 §6-13 | S5 | 아니오 |
| OI-099 | ③ | "엄격한 즉시 회수 요구 시 인증 proxy streaming 전환"의 MVP 적용 여부 | L313 | 50 §6-14 | S5 | 아니오 |
| OI-100 | ① | 영구 4xx/정책 거부는 "즉시 FAILED"이나 `jobs.status`에 FAILED 없음(DEAD로 볼지) | L163, L210, L918 | 60 F-01 | S1 | 아니오 |
| OI-101 | ① | outbox 전용 테이블 없음 — `jobs`가 outbox 역할인지 명시 없음 | L115, L160, L912~L928 | 60 F-02 | S1 | 아니오 |
| OI-102 | ② | `jobs.kind` 값·kind별 payload 스키마, dedupe key 형식(webhook·briefing 외) | L140, L160, L252, L915 | 60 F-03 | S1 | 아니오 |
| OI-103 | ② | lease 기간, lease 만료 시 되돌릴 상태(RETRY/QUEUED), attempts 증가 시점, 백오프 기본 간격 | L161, L163, L919~L922 | 60 F-04 | S1 | 아니오 |
| OI-104 | ② | `webhook_inbox` DEAD 조건, 처리 job DEAD 시 inbox 동기화 | L160, L908 | 60 F-05 | S2 | 아니오 |
| OI-105 | ② | 첨부 다운로드 짧은 URL TTL(PDF는 60초 명시) | L313, L1227, L1409 | 60 F-07 | S4 | 아니오 |
| OI-106 | ① | Owner 업로드는 `uploader_session_id` NULL이며 업로더 식별 컬럼 없음(감사 필요 여부) | L664, L1226 | 60 F-08 | S4 | 아니오 |
| OI-107 | ② | `P/assets/attachments` 201 응답, `P/jobs/{jid}` 응답 필드 | L1226, L1228 | 60 F-09 | S4 | 아니오 |
| OI-108 | ② | `/health/ready` "내부 네트워크/인증 제한" 방식 | L1279 | 60 F-11 | S1 | 아니오 |
| OI-109 | ① | TX13 "AI 일/월 budget" vs §8.3 비용 한도는 월만 있음(일은 호출 수 30/day) | L1120, L1332~L1333 | 70 A-01 | S3 | 아니오 |
| OI-110 | ② | 일 호출 수 집계 기준(KST 일 경계·created_at), FAILED/UNKNOWN 포함 여부 | L947, L1332 | 70 A-02 | S3 | 아니오 |
| OI-111 | ② | "프로젝트 동시 1" 강제 수단(DB/Redis) | L1120, L1332 | 70 A-03 | S3 | 아니오 |
| OI-112 | ① | UNKNOWN "provider 대사 후 정정" 기록 방식 — `ai_runs`에 updated_at·정정 컬럼 없음 | L942~L948, L1334 | 70 A-04 | S3 | 아니오 |
| OI-113 | ② | 모델 단가 "구성 관리" 저장 위치 | L1333 | 70 A-05 | S3 | 아니오 |
| OI-114 | ② | BRIEFING 출력(summary_md·highlights·next_steps)과 `briefings.title/body_md` 매핑 | L609~L610, L1320 | 70 A-09 | S3 | 아니오 |
| OI-115 | ② | 민감정보 마스킹 패턴·금칙 문구 목록·prompt_version 체계 | L1312~L1313 | 70 A-10 | S3 | 아니오 |
| OI-116 | ② | "공급자에 전송할 데이터 미리보기/처리 고지" 제공 위치·문구 | L1312 | 70 A-11 | S3, S4 | 아니오 |
| OI-117 | ② | 한국어 평가셋 저장 위치·형식·버전 관리 | L1338 | 70 A-12 | S6 | 아니오 |
| OI-118 | ② | §9.1에 경로가 없는 화면(포털 브리핑 상세, Owner 요청·검수·증빙 상세, 비밀 붙여넣기 UI, receipt 분실 안내)과 포털 브리핑 피드의 위치 | L188, L1255, L1363~L1376 | 80 §5-3·5-4 | S2~S5 | 아니오 |
| OI-119 | ④ | 신규 접수 경로 단수 `/request/new` vs 조회 경로 복수 `/requests/{rid}` | L193, L1373~L1374 | 80 §5-2 | S4 | 아니오 |
| OI-120 | ① | §9.3 "'AI 실패'만 표시" vs §7.8 공개 status "AI 실패 노출 금지" — 표시 대상 화면 | L1305, L1397 | 80 §5-5 | S4 | 아니오 |
| OI-121 | ② | fade 적용 대상·pulse 주기, 집중 문구 '오늘 17:00경'의 렌더링 규칙 | L1390, L1394 | 80 §5-8·5-9 | S2 | 아니오 |
| OI-122 | ② | `--status-scope` 고객 화면 사용 금지 여부 | L1305, L1387, L1397 | 80 §5-10 | S4 | 아니오 |
| OI-123 | ② | "모바일 44px 권장"이 SHOULD인지 T19 통과 조건인지 | L1390, L1479 | 80 §5-11 | S6 | 아니오 |
| OI-124 | ② | `GET P/audit` 반환 필드·마스킹·필터, `audit_logs.action` 값 목록 | L971, L1184 | 90 §6-1·6-2 | S1, S6 | 아니오 |
| OI-125 | ② | `product_events` event_type/event_key 목록과 KPI 매핑 | L87~L98, L982 | 90 §6-3, 95 §8-7 | S6 | 아니오 |
| OI-126 | ② | `deletion-request` 입력·응답 DTO, 후속 job, 요청 철회 가능 여부, 기록 위치(`deletion_requested_at` 추정) | L395, L1185 | 90 §6-4, 90 §3.3-2 | S6 | 아니오 |
| OI-127 | ② | 분석 이벤트 180일 후 "익명 집계" 저장 구조 | L1430 | 90 §6-7 | S6 | 아니오 |
| OI-128 | ② | FK 역순 삭제 순서가 예시("…순서 등") 수준 — 20·30·40 테이블 전체 순서 | L1433 | 90 §6-9 | S6 | 아니오 |
| OI-129 | ② | 경보 "실패율 급등"·"오류 급증" 수치 기준 | L1439 | 90 §6-10 | S6 | 아니오 |
| OI-130 | ① | "MVP 제한/v3"·"MVP 반영/v3 강화" 항목의 MVP 게이트 통과 기준 | L1530, L1538 | 95 §8-3 | S6 | 아니오 |
| OI-131 | ② | 검증 열이 TC가 아닌 항목(Gate Paid, v3 PoC, E2E, Gate 0)의 판정 기준 | L1530~L1531, L1541~L1544, L1549, L1588, L1591~L1592 | 95 §8-4 | S6 | 아니오 |
| OI-132 | ④ | 본문 S1·S6 명칭과 표의 Gate 0/Week 1~6 대응 미표기(`work/ROADMAP.md` 소관) | L1444, L1446~L1454 | 95 §8-5 | — | 아니오 |
| OI-133 | ② | "핵심 흐름 E2E 100%"의 핵심 흐름 목록 | L1344~L1361, L1483 | 95 §8-6 | S6 | 아니오 |
| OI-134 | ③ | Gate 0 "D01~10 개정 결정 검토" 수행 여부(`work/DECISIONS.md` 소관) | L1448 | 95 §8-9 | — | 아니오 |
| OI-135 | ④ | 95 §5의 70 문서 절 위치(§1·§3·§5)는 추정 — qa-docs 대조 결과 70 초안의 실제 절과 일치(해소 가능) | — | 95 §8-11 | — | 아니오 |

집계(스크립트 계수): 135건(① 42, ② 74, ③ 13, ④ 6) · 사용자 결정 필요 24건(OI-001~OI-024).
