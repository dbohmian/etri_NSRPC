import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
b = json.loads((DATA / "briefs.json").read_text(encoding="utf-8"))
w = json.loads((DATA / "weekly_focus.json").read_text(encoding="utf-8"))

for issue in [60, 1, 19, 47, 12]:
    print(f"===== {issue}호 단신 =====")
    for x in [x for x in b if x["issue"] == issue]:
        cat = x["category"] or "-"
        print(f"[{cat}] {x['title']}")
        print(f"  핵심: {x['key_summary'][:120]}")
        print(f"  bullets({len(x['bullets'])}): " + (x['bullets'][0][:80] if x['bullets'] else '(none)'))
        print(f"  시사점: {x['implication'][:120]}")
        print()
    wf = [x for x in w if x["issue"] == issue]
    if wf:
        wfx = wf[0]
        print(f"  >> Weekly Focus: {wfx['title']}")
        print(f"     섹션 {len(wfx['sections'])}개, 시사점 {len(wfx['implications'])}개")
    print()

print(f"총 단신 {len(b)}, Weekly Focus {len(w)}")
