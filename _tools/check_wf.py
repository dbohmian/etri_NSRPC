import json
from pathlib import Path
DATA = Path(__file__).resolve().parent.parent / "data"
w = json.loads((DATA / "weekly_focus.json").read_text(encoding="utf-8"))

# 시사점 0개인 weekly focus
no_impl = [x for x in w if not x["implications"]]
print(f"시사점 비어있는 Weekly Focus: {len(no_impl)} / {len(w)}")
for x in no_impl[:5]:
    print(f"  {x['issue']}호: {x['title'][:60]}")

# 섹션 수 분포
from collections import Counter
sec_cnt = Counter(len(x["sections"]) for x in w)
print(f"섹션 수 분포: {dict(sec_cnt)}")

# 12호 상세
wf12 = [x for x in w if x["issue"] == 12][0]
print(f"\n=== 12호 Weekly Focus 상세 ===")
print(f"제목: {wf12['title']}")
print(f"intro({len(wf12['intro'])}): {wf12['intro'][:200]}")
print(f"섹션 {len(wf12['sections'])}개:")
for s in wf12['sections']:
    print(f"  >> [{s['heading'][:50]}] bullets={len(s['bullets'])}")
print(f"시사점({len(wf12['implications'])}):")
for imp in wf12['implications']:
    print(f"  - {imp[:100]}")
