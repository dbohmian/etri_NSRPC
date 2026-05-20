import json
from pathlib import Path
DATA = Path(__file__).resolve().parent.parent / "data"
w = json.loads((DATA / "weekly_focus.json").read_text(encoding="utf-8"))
wf = [x for x in w if x["issue"] == 58][0]
print("title:", wf["title"])
print("intro len:", len(wf["intro"]))
print("intro:", repr(wf["intro"]))
print()
print("body_text first 800 chars:")
print(wf["body_text"][:800])
print()
print("sections:", len(wf["sections"]))
for s in wf["sections"][:3]:
    print(" >", s["heading"][:60], "| bullets=", len(s["bullets"]))
print("implications:", len(wf["implications"]))
