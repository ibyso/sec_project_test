import re,sys
from pathlib import Path
d=Path(sys.argv[1]); docs={p.stem:p.read_text(encoding="utf-8") for p in d.glob("[0-9]*.md")}
heads={k:set() for k in docs}
for k,v in docs.items():
    for m in re.finditer(r"^#{2,4}\s*§?(\d+(?:\.\d+)*)[ .]",v,re.M): heads[k].add(m.group(1))
bad={}
for k,v in docs.items():
    for m in re.finditer(r"docs/(\d\d_[a-z_]+)\.md`?\s*§(\d+(?:\.\d+)*)",v):
        t,s=m.group(1),m.group(2)
        if t not in docs: bad.setdefault(k,[]).append(f"{t} 없음"); continue
        if s not in heads[t]: bad.setdefault(k,[]).append(f"{t} §{s}")
tot=sum(len(re.findall(r"docs/\d\d_[a-z_]+\.md`?\s*§",v)) for v in docs.values())
print("교차 참조 총",tot,"건, 대상 절 없음:",sum(len(x) for x in bad.values()))
for k,x in bad.items(): print(k, sorted(set(x)))
