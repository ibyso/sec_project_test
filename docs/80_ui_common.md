# QuietBridge UI 공통 규약

> 상태: 초안 v1 (2026-12-10, T0-04) · 원본: `saas_prd_and_architecture_v2_updated.md`  
> PRD 근거 범위: §9.1(L1342~L1376), §9.2(L1378~L1390), §9.3(L1392~L1397), §11.1 T19(L1479)  
> 변경 규칙: 변경은 문서 끝에 날짜가 붙은 새 절로 추가하며, 뒤 절이 앞 절보다 우선한다.  
> 공통 규약: `docs/00_common.md` · DB 공통: `docs/02_db_core.md`

---

## §1 정보 구조·흐름도

### 1.1 흐름도 (PRD §9.1 L1344~L1361 원문)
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

### 1.2 화면 경로 전체 목록과 소유 문서
각 화면의 필수 UX 상태·API 매핑·문구 상세는 소유 문서 §4에 둔다. 이 표는 색인이다.

| 화면 / 경로 | 대상 | 흐름도 노드 | 소유 문서 | 근거 |
|---|---|---|---|---|
| (GitHub 로그인 진입 화면, 경로 미표기) | Owner | L | → `docs/10_auth_tenant.md` §4 | (PRD §9.1 L1346) |
| `/app` | Owner | D | → `docs/20_github_project_baseline.md` §4 | (PRD §9.1 L1365) |
| `/app/projects/new` | Owner | N, B | → `docs/20_github_project_baseline.md` §4 | (PRD §9.1 L1366) |
| `/app/projects/{pid}` | Owner | H, F | → `docs/20_github_project_baseline.md` §4 (집중·확인 슬롯 표시부는 `docs/30_focus_briefing.md` §4) | (PRD §9.1 L1367) |
| `/app/projects/{pid}/briefings` | Owner | R | → `docs/30_focus_briefing.md` §4 | (PRD §9.1 L1368) |
| `/app/projects/{pid}/requests` | Owner | I | → `docs/40_request_scope.md` §4 | (PRD §9.1 L1369) |
| `/app/projects/{pid}/milestones` | Owner | S | → `docs/50_review_signoff.md` §4 | (PRD §9.1 L1370) |
| `/app/settings` | Owner | — | → `docs/90_security_privacy_ops.md` §4 | (PRD §9.1 L1371) |
| `/p/{public_id}` | Visitor | K, P | → `docs/20_github_project_baseline.md` §4 (focus·next_check 표시부와 공개 브리핑 피드는 `docs/30_focus_briefing.md` §4) | (PRD §9.1 L1372) |
| `/p/{public_id}/request/new` | Visitor | Q | → `docs/40_request_scope.md` §4 | (PRD §9.1 L1373) |
| `/p/{public_id}/requests/{rid}` | Requester | T | → `docs/40_request_scope.md` §4 | (PRD §9.1 L1374) |
| `/p/{public_id}/reviews/{vid}` | Approver | V, O | → `docs/50_review_signoff.md` §4 | (PRD §9.1 L1375) |
| `/p/{public_id}/signoffs/{sid}` | Approver | Z, X | → `docs/50_review_signoff.md` §4 | (PRD §9.1 L1376) |

- 공개 URL 형식 `/p/{public_id}#t={secret}`, receipt 링크 `/p/{public_id}/requests/{rid}#r={secret}`의 fragment 교환 규칙 → `docs/10_auth_tenant.md` (PRD §4.2 L188, L193).
- 포털 페이지 GET은 아무 프로젝트 데이터도 제공하지 않고 공용 OG 문구만 제공 (PRD §4.2 L188) → `docs/10_auth_tenant.md`.
- 화면 숨김을 접근 통제 수단으로 사용하지 않는다; 권한은 서버에서 강제 (PRD §0 L14).

---

## §2 디자인 토큰·폰트·모션·접근성·모바일·카톡 인앱

### 2.1 디자인 토큰 (기존 브랜드 방향 유지)
| 토큰 | 값 | 용도 | 근거 |
|---|---|---|---|
| `--bg-canvas` | #FAF9F7 | warm white 배경 | (PRD §9.2 L1382) |
| `--text-primary` | #16161A | 본문·제목 | (PRD §9.2 L1383) |
| `--surface-focus` | #121926 | 집중 배너/CTA | (PRD §9.2 L1384) |
| `--accent-calm` | #8E7CC3 | 보조 장식/포인트(작은 본문 대비 확인 후 사용) | (PRD §9.2 L1385) |
| `--bg-calm-soft` | #F2EFF9 | 집중/구조화 안내 | (PRD §9.2 L1386) |
| `--status-scope` | #B4690E | 내부 범위 확인 필요 표시 | (PRD §9.2 L1387) |
| `--status-verified` | #2E6F5E | 승인 완료 표시 | (PRD §9.2 L1388) |

### 2.2 폰트
- Pretendard: 한글 (PRD §9.2 L1390).
- Newsreader/Instrument Serif: 숫자·영문 보조 (PRD §9.2 L1390).
- JetBrains Mono: 기술 ID(Owner 화면만) (PRD §9.2 L1390).
- 폰트는 자체 호스팅 및 라이선스 확인; 제3자 폰트 금지 (PRD §9.2 L1390).

### 2.3 모션
- 280~420ms fade (PRD §9.2 L1390).
- 집중 상태 pulse는 `prefers-reduced-motion` 적용 시 정지 (PRD §9.2 L1390).

### 2.4 접근성
- 색만으로 상태 표시 금지(상태 텍스트 병기) (PRD §9.2 L1390).
- WCAG 2.2 AA 대비 목표(일반 글자 4.5:1) (PRD §9.2 L1390).
- 키보드 focus·모달 focus trap·스크린리더 이름/상태 제공 (PRD §9.2 L1390).
- 모바일 터치 타깃 44px 권장 (PRD §9.2 L1390).
- 캔버스 서명 불가 시 동일 동의의 키보드 대체 방식 제공 (PRD §9.2 L1390) → 대체 동의 규칙 `docs/50_review_signoff.md` (PRD §5.4 L309).

### 2.5 모바일·카톡 인앱 브라우저
- iOS/Android 카톡 인앱 브라우저 지원 필수 (PRD §9.2 L1390).
- clipboard 실패 시 텍스트 선택으로 대체 (PRD §9.2 L1390; 복사 실패 시 선택 가능한 일반 텍스트 L254).
- 파일 업로드·OTP 앱 전환 후 복귀·새로고침 상태 복구 필수 (PRD §9.2 L1390).
- 카톡 인앱 fragment 보존 실테스트 및 실패 시 대체 UI(복사 링크 직접 입력/비밀 붙여넣기, 쿼리스트링 fallback 금지) → `docs/10_auth_tenant.md` (PRD §4.2 L188).

### 2.6 외부 자원 금지
- 제3자 폰트/분석/링크 프리뷰 금지 (PRD §9.2 L1390).
- 포털은 제3자 분석/광고/외부 이미지 금지 (PRD §4.2 L192).
- Markdown 렌더링: raw HTML 비활성, URL https만, script/onerror/javascript/data 및 외부 이미지 차단, 자동 링크 프리뷰 없음 (PRD §8.2 L1324). CSP 규칙 → `docs/90_security_privacy_ops.md` (PRD §10.1 L1407).

---

## §3 고객 문구 원칙

| 영역 | 원칙·예시 문구 | 근거 |
|---|---|---|
| 집중 | '현재 핵심 기능을 작업 중입니다. 남겨주신 요청은 오늘 17:00경부터 순차 확인할 예정입니다.' 답변 시각 보장 표현 금지 | (PRD §9.3 L1394) |
| 요청 | '정확한 전달을 위해 한 가지만 확인해 주세요.' 또는 '바로 전달하기'. AI가 비용·거절을 직접 판정하지 않는다 | (PRD §9.3 L1395) |
| 검수 | '이 검수 버전의 승인 기록이 저장되었습니다. PDF를 준비 중입니다.' '계약상 권한이 있는 담당자만 승인해 주세요.' | (PRD §9.3 L1396) |
| 오류 | 모든 오류는 원인과 가능한 조치를 안내; 'AI 실패'만 표시하고 접수 차단 금지 | (PRD §9.3 L1397) |
| 노출 범위 | 개발자에는 원문 접근 가능, 고객에게는 내부 AI 분석 비노출 | (PRD §9.3 L1397) |

공통 적용 규칙:
- 오류 메시지는 한국어, 세부 내부 예외 미노출 (PRD §7.1 L1131) → 오류 형식 `docs/00_common.md` §6.
- 확정 답변 시각처럼 보이지 않게 표현한다 (PRD §5.2 L248). 도메인별 고정 문구('예정 시간이 지났습니다. 순차 확인 중', '확인 예정 시간 미설정' 등)는 → `docs/30_focus_briefing.md` §4.
- '공식 인증/위변조 불가능' 표현 금지 (PRD §5.4 L312); 보안 PoC 통과 전 NDA 보장 표현 금지 (PRD §5.1 L220); 전자서명 효력·신원·법적 대표권·외부 위변조 방지 보장 문구 금지 (PRD §10.1 L1416).
- 근거 없는 배포·개발률·날짜·약속 금지 (PRD §5.2 L253) → `docs/30_focus_briefing.md`.

---

## §4 검증 기대값

### 4.1 T19 (PRD §11.1 L1479)
| 검증 항목 | 입력/조건 | 기대 결과 | 근거 |
|---|---|---|---|
| 카톡 링크(iOS) | iOS 카톡 인앱 브라우저에서 포털 링크 열기 | 포털 세션 성립 또는 대체 입력 UI 안내가 표시되고, 쿼리스트링으로 비밀이 전달되지 않는다 | (L1479, L188) |
| 카톡 링크(Android) | Android 카톡 인앱 브라우저에서 포털 링크 열기 | 위와 동일 | (L1479, L188) |
| 복사 fallback | 인앱 브라우저에서 clipboard API 실패 | 선택 가능한 일반 텍스트가 표시된다 | (L1479, L1390, L254) |
| OTP 앱 전환 | OTP 요청 후 메일 앱으로 전환했다가 복귀 | 입력 중 상태가 복구되어 OTP 입력을 계속할 수 있다 | (L1479, L1390) |
| 새로고침 복구 | 업로드·OTP 진행 중 새로고침 | 진행 상태가 복구된다 | (L1390) |
| 서명 | 모바일 캔버스 서명 | 서명 입력 가능; 캔버스 불가 시 키보드 대체 동의로 동일 동의 완료 가능 | (L1479, L1390) |
| 키보드 | 키보드만으로 주요 흐름 진행 | focus가 보이고 모달 내 focus trap이 동작한다 | (L1479, L1390) |
| 스크린리더 | 스크린리더로 상태 요소 탐색 | 컨트롤 이름과 상태가 읽힌다 | (L1479, L1390) |
| 감소 모션 | OS `prefers-reduced-motion` 활성 | 집중 상태 pulse가 정지한다 | (L1479, L1390) |
| 상태 텍스트 | 상태 배지 표시 | 색과 함께 텍스트로 상태가 표시된다(색만으로 구분하지 않음) | (L1479, L1390) |
| 빈/오류/로딩 | 데이터 없음·오류·로딩 상태 | 각 상태 UI가 있으며 오류는 원인과 가능한 조치를 안내한다 | (L1479, L1397) |

### 4.2 공통 UI 기대값 (§9.2·§9.3)
| 검증 항목 | 기대 결과 | 근거 |
|---|---|---|
| 대비 | 일반 글자 대비 4.5:1 이상(WCAG 2.2 AA 목표) | (L1390) |
| 터치 타깃 | 모바일 주요 타깃 44px 권장 충족 | (L1390) |
| 외부 자원 | 네트워크 요청에 제3자 폰트/분석/링크 프리뷰 요청이 없다 | (L1390) |
| 기술 ID 폰트 | 고객 화면에 기술 ID(JetBrains Mono 표시 대상)가 노출되지 않는다 | (L1390) |
| AI 장애 시 접수 | AI 장애 상황에서도 고객 접수가 차단되지 않는다 | (L1397) |
| 고객 노출 | 고객 화면에 내부 AI 분석이 노출되지 않는다 | (L1397) |
| 집중 문구 | 확인 예정 시각을 답변 보장처럼 표현하지 않는다 | (L1394, L248) |

도메인 화면별 기대값은 각 소유 문서 §5, TC 전체 목록 → `docs/95_test_release.md` §2.

---

## §5 미결·PRD 불명확

1. PRD L1346 vs L1363~L1376: 흐름도의 "GitHub 로그인" 화면과 랜딩 화면의 경로가 §9.1 표에 없다 → 10에서 경로 확정 필요(미정, PRD 근거 없음).
2. PRD L1373 vs L1374·L193: 신규 접수 경로는 단수 `/p/{public_id}/request/new`, 조회 경로는 복수 `/p/{public_id}/requests/{rid}`로 표기가 불일치한다(오기인지 의도인지 불명확).
3. PRD L1363~L1376: 포털 브리핑 상세(GET `Q/briefings/{bid}`, L1255), Owner 요청 상세, Owner 검수 버전/증빙 상세, 포털 비밀 붙여넣기 대체 UI(L188), receipt 분실 안내 화면의 별도 경로가 없다. 기존 경로 안의 하위 상태인지 별도 화면인지 미정.
4. PRD L1368 vs `_CONTRACT` §4.4: "포털 브리핑 피드"는 §9.1에 별도 경로가 없고 `/p/{public_id}`의 "공개 피드"(L1372)로만 존재한다. 본 문서는 `/p/{public_id}` 내부 피드 영역을 30 소유로 표기했다.
5. PRD L1397 vs L1305: §9.3은 "'AI 실패'만 표시"라고 하나 §7.8은 공개 요청 status에서 "내부 판정 진행 중/AI 실패는 노출 금지"라 한다. 'AI 실패' 표시 대상이 Owner 화면에 한정되는지 불명확.
6. PRD L1385: `--accent-calm`(#8E7CC3)은 "작은 본문 대비 확인 후 사용"으로 사용 가능 조건이 미확정.
7. PRD L1390: "Newsreader/Instrument Serif" 중 하나를 택하는지 둘 다 쓰는지 불명확. 폰트 라이선스 확인 미완(미확인).
8. PRD L1390: 280~420ms fade를 적용할 전환 대상과 pulse 주기가 정해지지 않았다.
9. PRD L1394: 집중 문구 예시의 '오늘 17:00경'이 `next_check_at`에서 어떻게 렌더링되는지(오늘/내일/요일 표현 규칙) 미정 → 30에서 확정 필요.
10. PRD L1387: `--status-scope`는 "내부 범위 확인 필요 표시"로 고객 화면 사용 금지 여부가 명시되지 않았다(내부 판정 비노출 원칙 L1305·L1397과 연결).
11. PRD L1390 "모바일 44px 권장": SHOULD 수준인지 T19 통과 조건인지 불명확.
