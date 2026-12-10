# 테스트·출시 게이트·추적

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §2.4(L85~L98), §3.2 tests(L143), §11(L1442~L1455), §11.1(L1457~L1483), §13(L1520~L1596), §14(L1599~L1620)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

## §1 KPI·파일럿 검증 (PRD §2.4)

- 파일럿 개발자 5명(각 1개 실프로젝트), 기존 1주 기준선 대비 베타 2주 이상 관찰. 개인 메시지 본문을 분석 이벤트에 저장하지 않는다. 표본이 작으므로 사업성을 확정하지 않는다 (L87).
- 아래 값은 초기 목표이며 실측이 아니다 (L85).

| 지표 | 정의 | 초기 성공 목표 | 근거 |
|---|---|---|---|
| 온보딩 성공률 | repo 연결+기준선 확정+공유 링크 발급 / 시도 개발자 | 4/5 이상 | L91 |
| 카톡→포털 전환 | 유효 포털 세션 / 개발자가 공유 완료 기록한 프로젝트(프로젝트별 방문 여부, 전달 대비 개인 전환율은 산출 불가) | 4/5 프로젝트 방문 | L92 |
| 브리핑 발행률 | 발행 완료 / 예정된 초안 기간(작업 없는 기간 제외) | 80% 이상 | L93 |
| 접수 성공률 | SUBMITTED 도달 / 접수 시작(취소·만료 포함) | 80% 이상 | L94 |
| 재촉 변화 | 개발자 자기기록의 주간 진행 문의 수, 이전 대비 | 중앙값 20% 감소 가설 | L95 |
| AI 수정률 | AI 제안 대비 개발자 최종 판정/요약 수정 건수 / 검토한 항목 | 측정 후 개선 기준 설정; 안전 실패 0 목표 | L96 |
| 검수 완료율 | 승인 완료 / 실제 발행한 검수 요청(철회 제외, 동일 버전 단위) | 80% 이상 또는 표본 부족 명시 | L97 |
| AI 원가 | 모델별 토큰·요청 비용/활성 프로젝트/월 | 예산 한도 이내, v2 가격 입력값 | L98 |

- 분석 이벤트 저장·보존(`product_events`, 180일 후 익명 집계) → `docs/90_security_privacy_ops.md` §2.

## §2 필수 검증 T01~T21 (PRD §11.1)

각 TC의 입력→기대 결과 상세는 "상세 기대값 소유" 문서 §5(공통 문서는 표기한 절)에 둔다. 배정 기준은 공통 계약 §4(PRD 절 소유)이며, TC가 여러 도메인에 걸치면 주 소유 1곳과 보조 참조를 적는다.

| TC | PRD 원문 요지 (L번호) | 상세 기대값 소유 | 보조 참조 |
|---|---|---|---|
| T01 | A의 Owner/portal/receipt/OTP로 B workspace/project/object 조회·변경 전부 거부; 복합 FK 교차 INSERT 실패, milestones expected_version 충돌, API `+09:00` 출력·오프셋 없는 입력 422 (L1461) | `docs/10_auth_tenant.md` §5 | `docs/02_db_core.md` §1·§7(복합 FK), `docs/20_github_project_baseline.md` §5(milestones), `docs/00_common.md` §5 |
| T02 | OAuth state 변조·재사용·다른 브라우저·CSRF·로그아웃 후 session 재사용 거부; primary·verified 이메일 없는 로그인 거부, beta 허용 확인, 동시 로그인 workspace 1개, 이메일 계정 식별·병합 없음 (L1462) | `docs/10_auth_tenant.md` §5 | — |
| T03 | 토큰 로그·리퍼러·캐시·카톡 preview에 secret 없음; 동시 회전 후 token 1개, 이전 session/OTP mutation 거부; 만료/폐기/종료 정책 (L1463) | `docs/10_auth_tenant.md` §5 | `docs/90_security_privacy_ops.md` §1 |
| T04 | 위조 installation_id·다른 repo·권한 부족 거부; private repo PR files API 권한 PoC, 수집/로그/LLM에 patch 없음; 두 번째 repo 연결 거부 (L1464) | `docs/20_github_project_baseline.md` §5 | — |
| T05 | 웹훅 중복/역전/누락·worker crash·Redis wipe·429·설치 해제→복원, full sync tombstone/재오픈/완료 이유, inbox 처리 job lease 복구, 동기화 지연과 권한 STALE 구분·CONNECTED에서만 쓰기 (L1465) | `docs/20_github_project_baseline.md` §5 | `docs/60_files_jobs_webhook.md` §5(inbox·lease) |
| T06 | 초기 기준선 확정 후 신규 이슈 미포함; 확정 baseline/child update/delete 거부, 후속 version+사용량 유지, 최초 DRAFT 기본값, 동시 활성화 최대 1, DRAFT 폐기 후 조회·목록 제외 (L1466) | `docs/20_github_project_baseline.md` §5 | `docs/40_request_scope.md` §5(사용량 원장) |
| T07 | 숨김/비공개 이슈·상위 마일스톤 정보가 공개 DTO/진척/AI 입력/브리핑에 없음; 산식 일치, NULL 완료 사유 미완료 및 경고, 삭제된 원계약 항목 안내 (L1467) | `docs/20_github_project_baseline.md` §5 | `docs/30_focus_briefing.md` §5, `docs/70_ai_pipeline.md` §3(입력 계약) |
| T08 | 집중 시작 경쟁/연장/종료/만료/지난 시각/휴무 기간·공지·슬롯 제외, next_check_at 우선순위, 슬롯/briefing_days 중복 거부; 집중 중 접수/미확인 수 보존 (L1468) | `docs/30_focus_briefing.md` §5 | `docs/20_github_project_baseline.md` §5(briefing_days, PATCH P) |
| T09 | 정기·수동 중복 job, 기간 경계/발행 지연/빈 기간/폐기/재생성, 열린 초안 수동·정정 생성 409, watermark 규칙; 카톡 문구 최종본 일치, 링크 회전, 철회 후 미공개 (L1469) | `docs/30_focus_briefing.md` §5 | — |
| T10 | 질문 0~2개/skip/AI 장애/새로고침/중복 submit/만료·receipt 분실/다른 브라우저; 다른 사람 요청 열람 차단 (L1470) | `docs/40_request_scope.md` §5 | `docs/10_auth_tenant.md` §3(R6 receipt 규칙) |
| T11 | 혼합 요청 독립 항목/판정/근거/회신, AI 실패 수동 처리, 원장 delta·잔여량 동시성 및 음수 방지 (L1471) | `docs/40_request_scope.md` §5 | `docs/70_ai_pipeline.md` §3(TRIAGE 스키마) |
| T12 | Issue 동시 생성/성공 응답 유실/원격 UNKNOWN→대사, 자동 중복 생성 없음; 회신 독립/부분 실패 재시도 (L1472) | `docs/40_request_scope.md` §5 | — |
| T13 | 검수 대상 변경/재요청, 이전 hash 거부; build_id 구분; OTP 다른 이메일·만료·5회 실패·재사용·다른 session·다른 버전 거부, 재시도/재발송 구분, PAUSED 409 및 RESUME, 동의 버전 422·전문 동결 (L1473) | `docs/50_review_signoff.md` §5 | `docs/10_auth_tenant.md` §3(R7 OTP 공통 규칙) |
| T14 | 동시 승인/반려, S3 실패/DB rollback, 원본·hash·서명 digest 검증; 불변 payload/child UPDATE/DELETE 일반 앱 role 거부; 접근성 대체 동의 (L1474) | `docs/50_review_signoff.md` §5 | `docs/02_db_core.md` §4(트리거 함수) |
| T15 | PDF 렌더 오류/재시도/worker kill/duplicate job, 승인 유지, 동일 snapshot·template, FAILED 같은 generation/READY 사고 새 generation, 긴 한글/페이지/서명, file://·내부 IP·외부 URL 차단 (L1475) | `docs/50_review_signoff.md` §5 | `docs/60_files_jobs_webhook.md` §5(job lease) |
| T16 | 파일 magic byte·대형 이미지·다른 project/uploader·공개 ACL 차단, 만료 URL/첨부·PDF 권한, staging orphan TTL 정리, 실제 악성코드 스캔, qb_cleanup 미참조 READY ATTACHMENT만 삭제·증빙 삭제 거부 (L1476) | `docs/60_files_jobs_webhook.md` §5 | `docs/00_common.md` §7(업로드 한도) |
| T17 | 한국어 AI 평가셋 §8.3; 비용 예약 경쟁/월 경계/UNKNOWN/한도 초과, 정상 수동 접수 유지, secret/개인정보 전송 검사 (L1477) | `docs/70_ai_pipeline.md` §5 | `docs/00_common.md` §7(AI 한도) |
| T18 | Markdown XSS, CSP, 로그 민감정보, 신뢰 proxy, IP+project/workspace limit, NAT/다중 IP, OTP 폭주 및 Redis 장애 안전 처리 (L1478) | `docs/90_security_privacy_ops.md` §5 | `docs/00_common.md` §7 |
| T19 | 모바일 카톡 iOS/Android 링크·복사 fallback·OTP 앱 전환·서명, 키보드/스크린리더·감소 모션·상태 텍스트·빈/오류/로딩 (L1479) | `docs/80_ui_common.md` §4 | — |
| T20 | 실제 PG16 migration/rollback, restore DB+객체·보존/삭제/법적 hold·백업 재파기, role 사전 생성 및 권한 검증, ai_runs 참조 jobs 최소 행 1년, 실패 작업 재처리, SLO 부하 측정 (L1480) | `docs/90_security_privacy_ops.md` §5 | `docs/02_db_core.md` §5·§8 |
| T21 | 파일럿 5개 프로젝트 실제 온보딩, 브리핑 발행·카톡 공유·접수·검수 완료, 수동 등록 fallback, KPI/AI 원가 기록 (L1481) | `docs/95_test_release.md` §1·§3 (이 문서) | — |

## §3 MVP 출시 게이트 (PRD §11, §11.1)

**MVP 출시 게이트** (L1483):
1. T01~T20 필수 통과(실제 악성코드 스캔 구현 및 T16 검증 포함).
2. 핵심 흐름 E2E 100%.
3. 심각/높음 보안 결함·데이터 손실·교차 노출 0.
4. 비밀 유출 0(테스트 범위).
5. DDL 적용/rollback 및 복구 리허설.
6. GitHub/OTP/LLM 공급자 실환경 또는 승인된 sandbox PoC.
7. 처리방침·보존/삭제·NDA·메일/AI 처리 정책 확인.
8. 운영 대응 담당자 지정.
- T21은 제한 파일럿 진입 후 측정하며 표본·실측으로 다음 릴리스 판단. 미통과 시 일반 베타 출시 보류, 제한된 테스트만. 결제 계약은 MVP 게이트가 아니다 (L1483).
- 보안/데이터 무결성은 일정 때문에 생략하지 않는다 (L1444).
- S6 출시 게이트 전 실제 악성코드 스캔 구현 및 T16 검증을 `work/ROADMAP.md` 필수 조건으로 등록한다 (L1444).
- AI 공급자 승인 게이트 미통과 시 수동 모드로 기술 검증은 가능하나 AI MVP 출시 게이트 미통과 (L1311) → 상세 `docs/70_ai_pipeline.md` §3.
- AI 출시 목표(내부 비밀 노출 0, 근거 ID 유효 100% 등) → `docs/70_ai_pipeline.md` §5 (L1338).

## §4 6주 로드맵 단계 요약 (PRD §11)

6주는 일정 목표이며 인력·PoC 결과에 따라 재산정. 첫 작업은 S1 기반(모노레포·DDL 마이그레이션·OAuth/세션·테넌트 격리 테스트)까지 진행하며 단계별 보고·승인 후 다음 단계로 진행. 유료 결제 작업을 포함하지 않는다 (L1444).

| 구간 | 범위 | 완료 조건 | 근거 |
|---|---|---|---|
| Gate 0 | 71개 추적표, MVP 범위 및 보존/데이터 정책, GitHub 권한/이메일/LLM PoC 계획 | D01~10 개정 결정 검토; P0 MVP 항목 설계 리뷰; 가용 인력·비용 확인 | L1448 |
| Week 1 | 기반 인프라, OAuth/session/테넌트, DDL migration, design system; private repo·OTP/LLM PoC | 실제 PG16 migration/rollback, 교차 테넌트 테스트, 외부 권한/데이터 정책 확인 | L1449 |
| Week 2 | GitHub 연결/웹훅/대사, 프로젝트·포털 토큰·baseline·집중 | 신규 비공개/기준선 오염 방지, 회전/권한 해제/재오픈/누락 복구 E2E | L1450 |
| Week 3 | 브리핑 scheduler/초안·공개율·발행·카톡 공유 | 기간 경계/중복/숨김/철회, 카톡 인앱 복사/링크 테스트 | L1451 |
| Week 4 | 무로그인 요청·receipt·항목/수정 원장/회신/Issue 작업 | AI 장애 접수, 혼합 항목, 판정 원장, 원격 UNKNOWN 대사, 인젝션 테스트 | L1452 |
| Week 5 | 버전 검수·OTP·서명·PDF·반려/재검수 | 경쟁 승인·만료·해시·PDF 실패/복구, 불변 DB/파일, 양측 다운로드 | L1453 |
| Week 6 | 통합 QA·보안·복구·실제 악성코드 스캔 검증·무료 베타 준비 | MVP 출시 게이트 전부 통과 후 파일럿 5명 온보딩, KPI 측정 시작 | L1454 |
| 베타 이후 | 최소 2주 실사용 검증 | 지표 평가/지원·원가 개선, v2 결제 진입 결정 | L1455 |

## §5 검수 71건 추적표 (PRD §13)

- 상태는 **설계 반영** 또는 **후속 이관**이지 구현 완료가 아니다. v2/v3 항목은 설계 경계/후속 검증 조건을 남기고 MVP 코드에서 제외한다 (L1522).
- "반영 docs" 열은 PRD "반영 위치"의 각 절을 공통 계약 §4.1 배정표로 변환한 것이다. 변환 규칙: §0→00 §1, §2.2→00 §2, §2.4→95 §1, §3.3→00 §3·60 §3, §4.1·§4.2→10(검수 OTP 흐름은 50), §4.3→00 §4·도메인 §2, §5.1→20, §5.2→30, §5.3→40, §5.4→50, §6.2→테이블 소유 문서 §2(+02 §3·§4), §6.3→02 §6·§7, §7.x→계약 §4.3 엔드포인트 소유 문서 §3(공통 규약 00 §5·§6), §8.1~8.2·§8.3 평가셋→70, §8.3 수치 한도→00 §7, §9.1→80 §1·도메인 §4, §9.2·§9.3→80 §2·§3, §10.x→90, §11→95, §12→01 §2. 문서명은 번호만 적는다(예: `20` = `docs/20_github_project_baseline.md`).

| # | 검수 ID | 우선순위 | 릴리스 | PRD 반영 위치 | 검증 | 반영 docs (절) | PRD 줄 |
|---|---|---|---|---|---|---|---|
| 1 | AUTH-01 | P0 | MVP | §4.1, §6.2~3 | T01 | 10 §1·§3, 02 §6·§7, 각 테이블 소유 문서 §2 | L1526 |
| 2 | AUTH-02 | P0 | MVP | §4.2, §5.3, §7.6 | T10 | 10 §3, 40 §3 | L1527 |
| 3 | AUTH-03 | P0 | MVP | §4.2, §5.4 | T13~14 | 10 §3, 50 §3 | L1528 |
| 4 | AUTH-05 | P0 | MVP | §4.2, §10.1 | T03, T18 | 10 §3, 90 §1 | L1529 |
| 5 | GH-01 | P0 | MVP 제한 / v3 | §2.2, §5.1, §12.2 | T04, v3 복수 repo | 00 §2, 20 §2·§3, 01 §2 | L1530 |
| 6 | GH-02 | P0 | MVP 제한 / v3 | §2.2, §5.1, §12.2 | T04, v3 GraphQL PoC | 00 §2, 20 §3, 01 §2 | L1531 |
| 7 | GH-03 | P0 | MVP | §5.1, §7.4 | T04 | 20 §3, 40 §3 | L1532 |
| 8 | GH-04 | P0 | MVP | §5.1, §7.2 | T04 | 20 §3 | L1533 |
| 9 | SCOPE-01 | P0 | MVP | §5.1, §6.2~3 | T06 | 20 §2·§3, 02 §6(TX03) | L1534 |
| 10 | SCOPE-02 | P0 | MVP | §5.3, §6.2, §7.4 | T11 | 40 §2·§3 | L1535 |
| 11 | SIGN-01 | P0 | MVP | §5.4, §6.2~3 | T13 | 50 §2·§3, 02 §6(TX09) | L1536 |
| 12 | SIGN-02 | P0 | MVP | §5.4, §6.2, §10.2 | T14, T20 | 50 §2·§3, 02 §4·§5, 90 §1·§2 | L1537 |
| 13 | SIGN-03 | P0 | MVP 반영 / v3 강화 | §5.4, §10.1, §12.2 | T13~14 | 50 §3, 90 §1, 01 §2 | L1538 |
| 14 | AI-01 | P0 | MVP | §8.1~3 | T17 | 70 §3·§5, 00 §7 | L1539 |
| 15 | AI-02 | P0 | MVP | §8.1, §10.1 | T17, T20 | 70 §3, 90 §1 | L1540 |
| 16 | BILL-01 | P0 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1541 |
| 17 | BILL-02 | P0 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1542 |
| 18 | BILL-03 | P0 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1543 |
| 19 | BILL-04 | P0 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1544 |
| 20 | DATA-01 | P0 | MVP | §4.1, §6.2~3 | T01 | 10 §1·§3, 02 §6·§7 | L1545 |
| 21 | AUTH-04 | P1 | MVP | §4.2, §7.2 | T03 | 10 §3 | L1546 |
| 22 | AUTH-06 | P1 | MVP | §8.3, §10.1 | T17~18 | 00 §7, 90 §1 | L1547 |
| 23 | AUTH-07 | P1 | MVP | §4.2, §7.2 | T02 | 10 §3 | L1548 |
| 24 | AUTH-08 | P1 | MVP 제한 / v3 | §2.2, §4.1, §12.2 | v3 역할별 E2E | 00 §2, 10 §1, 01 §2 | L1549 |
| 25 | AUTH-09 | P1 | MVP | §4.2, §6.3 TX02 | T03 | 10 §3, 02 §6(TX02) | L1550 |
| 26 | GH-05 | P1 | MVP | §3.3, §5.1 | T05 | 00 §3, 60 §3, 20 §3 | L1551 |
| 27 | GH-06 | P1 | MVP | §5.1, §4.3 | T05 | 20 §2·§3 | L1552 |
| 28 | GH-07 | P1 | MVP | §5.1~2 | T07, T09 | 20 §3, 30 §3 | L1553 |
| 29 | GH-08 | P1 | MVP | §5.1~2 | T07 | 20 §3, 30 §3 | L1554 |
| 30 | GH-09 | P1 | MVP | §5.1~2, §7.8 | T07 | 20 §3, 30 §3, 40 §3 | L1555 |
| 31 | GH-10 | P1 | MVP 제한 / v3 | §2.2, §5.1, §12.2 | T04 | 00 §2, 20 §3, 01 §2 | L1556 |
| 32 | SCOPE-03 | P1 | MVP | §4.3, §5.3, §6.2 | T10~11 | 00 §4, 40 §2·§3 | L1557 |
| 33 | SCOPE-04 | P1 | MVP | §5.3, §7.6 | T10 | 40 §3 | L1558 |
| 34 | SCOPE-05 | P1 | MVP | §5.3, §6.3 TX07 | T11 | 40 §3, 02 §6(TX07) | L1559 |
| 35 | SCOPE-06 | P1 | MVP | §5.3, §7.4 | T12 | 40 §3 | L1560 |
| 36 | SCOPE-07 | P1 | MVP | §5.3, §7.4 | T12 | 40 §3 | L1561 |
| 37 | SCOPE-08 | P1 | MVP | §5.3, §6.2 | T11 | 40 §2·§3 | L1562 |
| 38 | FOCUS-01 | P1 | MVP 제한 / v3 | §2.2, §5.2, §12.2 | T08 | 00 §2, 30 §3, 01 §2 | L1563 |
| 39 | FOCUS-02 | P1 | MVP 제한 / v3 | §5.2, §12.2 | T08 | 30 §3, 01 §2 | L1564 |
| 40 | FOCUS-03 | P1 | MVP | §5.2, §6.3 TX04 | T08 | 30 §3, 02 §6(TX04) | L1565 |
| 41 | BRIEF-01 | P1 | MVP | §5.2, §6.3 TX05 | T09 | 30 §3, 02 §6(TX05) | L1566 |
| 42 | BRIEF-02 | P1 | MVP | §5.2, §7.3 | T09 | 30 §3 | L1567 |
| 43 | BRIEF-03 | P1 | MVP | §5.1 | T07 | 20 §3 | L1568 |
| 44 | SIGN-04 | P1 | MVP | §4.2, §5.4, §7.6 | T13 | 10 §3, 50 §3 | L1569 |
| 45 | SIGN-05 | P1 | MVP | §4.3, §5.4 | T13~14 | 00 §4, 50 §2·§3 | L1570 |
| 46 | SIGN-06 | P1 | MVP | §5.4, §7.5~6 | T15 | 50 §3 | L1571 |
| 47 | SIGN-07 | P1 | MVP | §5.4, §6.3 TX10 | T14 | 50 §3, 02 §6(TX10) | L1572 |
| 48 | SIGN-08 | P1 | MVP | §5.4, §7.5~6 | T15~16 | 50 §3 | L1573 |
| 49 | AI-03 | P1 | MVP | §5.3, §8.2 | T11, T17 | 40 §3, 70 §3 | L1574 |
| 50 | AI-04 | P1 | MVP 제한 / v3 | §2.2, §8.3, §12.2 | T16~17 | 00 §2, 00 §7, 01 §2 | L1575 |
| 51 | AI-05 | P1 | MVP | §3.3, §5.3, §8 | T10, T17 | 00 §3, 60 §3, 40 §3, 70 §3 | L1576 |
| 52 | AI-06 | P1 | MVP | §8.2~3 | T17 | 70 §3·§5 | L1577 |
| 53 | AI-07 | P1 | MVP | §8.2, §10.1 | T18 | 70 §3, 90 §1 | L1578 |
| 54 | BILL-05 | P1 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1579 |
| 55 | BILL-06 | P1 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1580 |
| 56 | BILL-07 | P1 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1581 |
| 57 | BILL-08 | P1 | v2 이관 | §12.1 | Gate Paid | 01 §2 | L1582 |
| 58 | DATA-02 | P1 | MVP | §3.3, §8.3, §10.1 | T16 | 00 §3, 60 §3, 00 §7, 90 §1 | L1583 |
| 59 | DATA-03 | P1 | MVP | §5.4, §10.1 | T15 | 50 §3, 90 §1 | L1584 |
| 60 | DATA-04 | P1 | MVP | §10.1~2 | T20 | 90 §1·§2 | L1585 |
| 61 | DATA-05 | P1 | MVP | §3.3, §6.2 | T05, T15, T20 | 00 §3, 60 §2·§3 | L1586 |
| 62 | DATA-06 | P1 | MVP | §10.3, §11 | T20 | 90 §1, 95 §3·§4 | L1587 |
| 63 | UX-01 | P1 | MVP | §7, §9.1 | T19, E2E | 00 §5·§6, 각 도메인 문서 §3·§4, 80 §1 | L1588 |
| 64 | UX-02 | P1 | MVP | §5.2, §9.3 | T08, T19 | 30 §3·§4, 80 §3 | L1589 |
| 65 | MVP-01 | P1 | MVP | §2.4, §11 | T21 | 95 §1·§3·§4 | L1590 |
| 66 | MVP-02 | P1 | MVP | §2, §11~12 | Gate 0, MVP Gate | 00 §2, 01 §1·§2, 95 §3·§4 | L1591 |
| 67 | SCOPE-09 | P2 | MVP 제한 / v3 | §5.3, §12.2 | T11, v3 change order | 40 §3, 01 §2 | L1592 |
| 68 | BRIEF-04 | P2 | MVP | §5.2, §9.2 | T09, T19 | 30 §3·§4, 80 §2 | L1593 |
| 69 | DATA-07 | P2 | MVP | §6.2~3 | T06, T11, T20 | 02 §3·§4·§6·§7, 각 테이블 소유 문서 §2 | L1594 |
| 70 | UX-03 | P2 | MVP | §9.2, §5.4 | T19 | 80 §2, 50 §3·§4 | L1595 |
| 71 | MVP-03 | P2 | MVP | §2.4, §5.3, §9 | T19, T21 | 95 §1, 40 §3, 80 §1 | L1596 |

- 집계(스크립트 계수): 총 71건 = P0 20 + P1 46 + P2 5 (PRD L1604 "71건(P0 20, P1 46, P2 5)"와 일치).

## §6 테스트 디렉터리 (PRD §3.2)

```text
backend/tests/{unit,integration,contract,e2e,security}/
```
(PRD L143)

- CI 단계(lint, typecheck, unit, integration(PG16/Redis), OpenAPI diff, migration test, e2e, secret scan, dependency/container scan) → `docs/90_security_privacy_ops.md` §1 (L1437).
- Portal DTO 테스트는 허용 필드의 정확한 집합 및 비공개 sentinel 검사로 회귀 방지 (L1305) → 공개 DTO 소유 문서 `docs/20_github_project_baseline.md` §3, `docs/40_request_scope.md` §3.
- 테스트 DB는 Alembic 업그레이드 전 NOLOGIN role(`qb_retention`·`qb_cleanup`) 생성, role 부재 오류와 불변 예외 구분 (L1001, L1104) → `docs/02_db_core.md` §5.

## §7 구현 전 확인 사항 (PRD §14)

**근거 자료** (L1601~L1609): 1차 원문 `saas_prd_and_architecture.md`, 1차 검수 `QuietBridge_1차_설계_검수.xlsx`(71건: P0 20, P1 46, P2 5; D01~D10), `PRD_REVIEW_V2.md`, GitHub·Toss·법률 공식 문서 링크, RFC 8785 JCS(구현 라이브러리·test vector는 PoC에서 선정). 이 문서들은 PRD 외부 문서로 열람하지 않았다(§8 참조).

**실제 구현 전에 확인할 사항** (L1611~L1618):
1. 개발 인원·가용 시간·인프라 예산 및 이메일 발송 공급자 선정; 6주 목표 재산정.
2. private repo GitHub App 설치·재연동·최소 권한·원격 Issue 대사, 카톡 인앱 fragment 링크 교환 실제 검증.
3. LLM 공급자/모델·데이터 처리 계약 및 리전·보존 설정, 비용/한국어 품질 평가와 한도 확정.
4. 지정 이메일 검수 정책 및 개인정보/전자서명·보존기간·처리방침의 법률/계약 검토.
5. PG16 실제 마이그레이션, 애플리케이션 트랜잭션·권한·부하·복구·침투 테스트. 정적 검토를 실행 검증으로 오인하지 않는다.
6. 사용자가 지정하지 않은 초기 정책(활성 프로젝트 1개, 단일 Owner, 토큰·OTP 수명, AI 예산, 보존기간, 성능/KPI 목표 등)은 검수 기반 제안값. 변경 시 관련 PRD·DDL·API·테스트를 동시에 개정한다.

**다음 개발 산출물** (L1620): §6 기준 Alembic migration 및 실제 PG16 제약 테스트, §7 OpenAPI 3.1 명세와 생성 DTO, §11 테스트 스켈레톤. 이외 신규 기능이나 v2/v3 코드 스캐폴딩은 MVP에 포함하지 않는다. (마이그레이션 전략 → `docs/02_db_core.md` §8)

## §8 미결·PRD 불명확

1. **PRD 외부 문서 참조(미확인)**: L5·L11·L151·L1604~L1605의 `QuietBridge_1차_설계_검수.xlsx`, `PRD_REVIEW_V2.md`, `saas_prd_and_architecture.md`는 열람하지 않았다. §13 71건의 원 검수 내용은 PRD 표 요약만 근거로 한다. (OI-049)
2. **71건 수 확인**: PRD §13 표 데이터 행(L1526~L1596)을 스크립트로 세어 71행, 우선순위 P0 20·P1 46·P2 5로 L1604 기재와 일치. 릴리스 구분: MVP·MVP 반영/v3 강화·MVP 제한/v3·v2 이관 혼재(아래 3번).
3. **PRD L1530 등 "MVP 제한 / v3"**, L1538 "MVP 반영 / v3 강화": 같은 항목이 MVP와 후속 릴리스에 걸쳐 있어 MVP 게이트 통과 기준이 "제한 규칙 준수"인지 명확화 필요. (OI-130)
4. **검증 열이 TC가 아닌 항목**: BILL-01~08 "Gate Paid"(L1541~L1544, L1579~L1582), GH-01 "v3 복수 repo"·GH-02 "v3 GraphQL PoC"(L1530~L1531), AUTH-08 "v3 역할별 E2E"(L1549), UX-01 "E2E"(L1588), MVP-02 "Gate 0, MVP Gate"(L1591), SCOPE-09 "v3 change order"(L1592). MVP 게이트에서 T번호 없는 E2E·Gate 0 판정 기준 미정. (OI-131)
5. **PRD L1444 vs L1446~L1454**: 본문은 "S1", "S6" 단계 명칭을 쓰고 표는 "Gate 0/Week 1~6"을 쓴다. S번호와 Week의 대응이 PRD에 명시되지 않음(`work/ROADMAP.md` 소관). (OI-132)
6. **PRD L1483**: "핵심 흐름 E2E 100%"의 핵심 흐름 목록 미정(PRD 근거 없음). §9.1 흐름도(L1344~L1361)를 기준으로 할지 결정 필요. (OI-133)
7. **PRD §2.4 KPI vs §6.2**: KPI 산출용 이벤트(공유 완료, 포털 세션, 접수 시작 등)를 `product_events`의 어떤 event_type으로 기록할지 미정 → 90 §6과 연동. (OI-125)
8. **PRD L1557 SCOPE-03 "ai_analysis_json 불일치"**: 현재 DDL에 `ai_analysis_json` 컬럼은 없고 `request_items.ai_proposal`(L723)·`client_requests.public_summary`(L683)로 대체됨. 반영 위치(§4.3, §5.3, §6.2)와 본문 일치 확인.
9. **D01~D10 반영 확인(95 소유 범위)**: D10 "6주 목표(보장 아님)"은 §11 L1444에 반영 확인. Gate 0의 "D01~10 개정 결정 검토"(L1448) 수행 여부는 `work/DECISIONS.md` 소관(미확인). (OI-134)
10. **§13 반영 위치 vs 본문 점검**: 71행의 반영 위치 절이 모두 PRD에 존재함을 확인(§2.2, §3.3, §4.1~§4.3, §5.1~§5.4, §6.2~§6.3, §7.2~§7.8, §8.1~§8.3, §9.1~§9.3, §10.1~§10.3, §11, §12.1~§12.2). 각 절이 해당 문제를 실제로 다루는지의 세부 검토는 각 소유 문서 §6에 위임.
11. **다른 문서 절 위치 대조**: §2·§5의 절 번호를 실제 초안 절 제목과 대조해 수정함(70: 정책·입출력·스키마·비용은 §3, 평가셋·T17은 §5; 10: receipt R6·OTP R7은 §3). 초안 개정 시 재대조 필요. (OI-135)
