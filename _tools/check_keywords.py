import json
from pathlib import Path
from collections import Counter
DATA = Path(__file__).resolve().parent.parent / "data"
b = json.loads((DATA / "briefs.json").read_text(encoding="utf-8"))
w = json.loads((DATA / "weekly_focus.json").read_text(encoding="utf-8"))

print("=== 단신 키워드 샘플 ===")
for issue in [60, 47, 19, 12, 1]:
    for x in [x for x in b if x["issue"] == issue][:2]:
        print(f"  {issue}호: {x['title'][:50]}")
        print(f"    keywords: {x['keywords']}")

print()
print("=== Weekly Focus 키워드 + intro 폴백 샘플 ===")
for issue in [60, 12, 13, 47]:
    wf = [x for x in w if x["issue"] == issue]
    if not wf: continue
    x = wf[0]
    print(f"  {issue}호: {x['title'][:60]}")
    print(f"    keywords: {x['keywords']}")
    intro = x['intro'][:150] if x['intro'] else "(없음)"
    print(f"    intro: {intro}")

print()
# 전체 키워드 빈도
all_kws = []
for x in b:
    all_kws.extend(x['keywords'])
for x in w:
    all_kws.extend(x['keywords'])
print("=== 전체 상위 키워드 ===")
for kw, c in Counter(all_kws).most_common(30):
    print(f"  {kw}: {c}")

print()
# intro 없는 weekly focus 개수
no_intro = [x for x in w if not x['intro']]
print(f"intro 없는 Weekly Focus: {len(no_intro)} / {len(w)}")
