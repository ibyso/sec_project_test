"""T0-04 docs 초안 검증 스크립트 (head_agent). 사용: uv run python check_docs.py <draft_dir> <prd_path>"""
import re
import sys
from pathlib import Path

draft_dir = Path(sys.argv[1])
prd = Path(sys.argv[2]).read_text(encoding="utf-8").splitlines()

FILES = ["00_common", "01_architecture", "02_db_core", "10_auth_tenant", "20_github_project_baseline",
         "30_focus_briefing", "40_request_scope", "50_review_signoff", "60_files_jobs_webhook",
         "70_ai_pipeline", "80_ui_common", "90_security_privacy_ops", "95_test_release"]
TABLES = {
    "00_common": "idempotency_records",
    "10_auth_tenant": "users beta_allowlist workspaces dev_sessions oauth_attempts portal_tokens portal_sessions",
    "20_github_project_baseline": "github_installations projects milestones github_items github_item_events baselines baseline_items",
    "30_focus_briefing": "response_slots focus_sessions briefings briefing_sources briefing_withdrawals briefing_share_events",
    "40_request_scope": "client_requests request_grants request_attachments request_items scope_decisions revision_ledger request_messages issue_operations",
    "50_review_signoff": "review_versions otp_challenges review_events signoffs signoff_notes pdf_artifacts download_grants otp_mail_secrets",
    "60_files_jobs_webhook": "assets webhook_inbox jobs",
    "70_ai_pipeline": "ai_runs",
    "90_security_privacy_ops": "audit_logs product_events",
}
OWNER = {t: f for f, ts in TABLES.items() for t in ts.split()}
fails = []

docs = {}
for f in FILES:
    p = draft_dir / f"{f}.md"
    if not p.exists():
        fails.append(f"파일 없음: {f}.md")
        continue
    docs[f] = p.read_text(encoding="utf-8")
print(f"[1] 파일 {len(docs)}/13개, 줄 수: " + ", ".join(f"{k}={v.count(chr(10))}" for k, v in docs.items()))
norm = {k: "\n".join(l.rstrip() for l in v.splitlines()) for k, v in docs.items()}

# [2] DDL: PRD §6.2 코드 블록 문장 단위 원문 대조
start = next(i for i, l in enumerate(prd) if l.startswith("### 6.2"))
i = next(j for j in range(start, len(prd)) if prd[j].startswith("```sql")) + 1
end = next(j for j in range(i, len(prd)) if prd[j].startswith("```"))
stmts, cur, in_dollar = [], [], False
for ln in range(i, end):
    line = prd[ln].rstrip()
    if not cur and not line.strip():
        continue
    cur.append((ln + 1, line))
    if line.count("$$") % 2 == 1:
        in_dollar = not in_dollar
    if not in_dollar and line.split("--")[0].rstrip().endswith(";"):
        stmts.append(cur)
        cur = []
if cur:
    stmts.append(cur)
print(f"[2] PRD DDL 문장 {len(stmts)}개 (L{i+1}~L{end})")
tables_seen = set()
for s in stmts:
    for _, c in s:
        if c.lstrip().startswith("--") and not any(c in v for v in norm.values()):
            fails.append(f"DDL 주석 누락: {c[:60]}")
    s = [(n, l) for n, l in s if not l.lstrip().startswith("--")]
    if not s:
        continue
    text = "\n".join(l for _, l in s)
    head = text.lstrip()
    tname = None
    if re.match(r"CREATE (UNIQUE )?INDEX|CREATE TRIGGER", head):
        m = re.search(r"\bON (\w+)", head)
    else:
        m = re.match(r"CREATE TABLE (\w+)", head) or re.match(r"ALTER TABLE (?:ONLY )?(\w+)", head) \
            or re.match(r"COMMENT ON (?:TABLE|COLUMN) (\w+)", head)
    if m and m.group(1) in OWNER:
        tname = m.group(1)
    if head.startswith("CREATE TABLE"):
        tables_seen.add(re.match(r"CREATE TABLE (\w+)", head).group(1))
    exp = OWNER.get(tname, "02_db_core") if tname else "02_db_core"
    where = [k for k, v in norm.items() if text in v]
    total = sum(v.count(text) for v in norm.values())
    if total != 1 or where != [exp]:
        fails.append(f"DDL L{s[0][0]} '{head[:50]}' 기대={exp} 실제={where} 횟수={total}")
missing_t = set(OWNER) - tables_seen
extra_t = tables_seen - set(OWNER)
print(f"    PRD CREATE TABLE {len(tables_seen)}개, 배정에 없는 테이블={sorted(extra_t)}, PRD에 없는 배정={sorted(missing_t)}")

# [3] 엔드포인트: PRD §7.2~7.7 표의 경로가 소유 문서에 있는지
EP_OWNER = [
    (r"^/auth/github/(login|callback)$|^/auth/logout$|^/app/me$|^W$|portal-token|^Q/session", "10_auth_tenant"),
    (r"^W/github|install/callback|^W/projects$|^P$|^P/(activate|status|discard|github|milestones$|milestones/\{mid\}$|baselines)|^Q$", "20_github_project_baseline"),
    (r"response-slots|^P/focus|^P/briefings|^Q/briefings", "30_focus_briefing"),
    (r"^P/requests|^Q/requests", "40_request_scope"),
    (r"^P/milestones/\{mid\}/reviews|^P/reviews|^P/signoffs|^Q/reviews|^Q/signoffs", "50_review_signoff"),
    (r"assets|^P/jobs|webhooks|health", "60_files_jobs_webhook"),
    (r"^P/audit$|deletion-request", "90_security_privacy_ops"),
]
s72 = next(i for i, l in enumerate(prd) if l.startswith("### 7.2"))
s78 = next(i for i, l in enumerate(prd) if l.startswith("### 7.8"))
eps = []
for ln in range(s72, s78):
    m = re.match(r"\| ((?:GET|POST|PUT|PATCH|DELETE)(?:/(?:GET|POST|PUT|PATCH|DELETE))*) `([^`]+)`", prd[ln])
    if m:
        eps.append((ln + 1, m.group(1), m.group(2)))
for ln, meth, path in eps:
    owner = next((o for rx, o in EP_OWNER if re.search(rx, path)), None)
    if owner is None:
        fails.append(f"EP 배정 규칙 없음 L{ln} {path}")
        continue
    if owner not in docs:
        continue
    full = path.replace("P", "/app/projects/{pid}", 1) if path.startswith("P") else            path.replace("W", "/app/workspaces/{wid}", 1) if path.startswith("W") else            path.replace("Q", "/portal/{public_id}", 1) if path.startswith("Q") else path
    if not any(re.search(re.escape(x) + r"(?![\w/{-])", docs[owner]) for x in {path, full}):
        fails.append(f"EP 누락 L{ln} {meth} {path} → {owner}")
print(f"[3] PRD 엔드포인트 {len(eps)}개 확인")

# [4] TX·TC
if "02_db_core" in docs:
    miss = [f"TX{n:02d}" for n in range(1, 15) if f"TX{n:02d}" not in docs["02_db_core"]]
    if miss: fails.append(f"02 TX 누락 {miss}")
if "95_test_release" in docs:
    miss = [f"T{n:02d}" for n in range(1, 22) if not re.search(rf"\bT{n:02d}\b", docs["95_test_release"])]
    if miss: fails.append(f"95 TC 누락 {miss}")
print("[4] TX01~TX14(02), T01~T21(95) 확인")

# [5] 머리말·절 구조·금지어
DOMAIN = ["10_auth_tenant", "20_github_project_baseline", "30_focus_briefing", "40_request_scope",
          "50_review_signoff", "60_files_jobs_webhook", "70_ai_pipeline", "90_security_privacy_ops"]
for k, v in docs.items():
    if "상태: 초안 v1" not in v or "뒤 절이" not in v:
        fails.append(f"머리말 불일치 {k}")
    if re.search(r"archive/", v, re.I) and k != "01_architecture":
        fails.append(f"archive 언급 {k}")
    if k in DOMAIN:
        for n in range(1, 7):
            if not re.search(rf"^## §?{n}[ .]", v, re.M):
                fails.append(f"절 §{n} 없음 {k}")
    refs = len(re.findall(r"(?<![A-Za-z])L\d{2,4}\b", v))
    if refs < 10:
        fails.append(f"근거 표기 부족 {k} ({refs})")

print("\n결과:", "통과" if not fails else f"실패 {len(fails)}건")
for f in fails:
    print(" -", f)
