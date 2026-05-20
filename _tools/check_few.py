import json
from pathlib import Path
DATA = Path(__file__).resolve().parent.parent / "data"
w = json.loads((DATA / "weekly_focus.json").read_text(encoding="utf-8"))
for issue in [2, 14, 17]:
    wf = [x for x in w if x["issue"] == issue][0]
    print(f"===== {issue}호 =====")
    print(f"intro: {wf['intro']}")
    print(f"sections count: {len(wf['sections'])}")
    for i, s in enumerate(wf["sections"][:5]):
        h = s["heading"][:80]
        print(f"  sec{i}: heading={h!r} bullets={len(s['bullets'])}")
    print(f"body_text[:700]:")
    print(wf["body_text"][:700])
    print()
