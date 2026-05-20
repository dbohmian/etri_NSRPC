import json
from pathlib import Path
DATA = Path(__file__).resolve().parent.parent / "data"
w = json.loads((DATA / "weekly_focus.json").read_text(encoding="utf-8"))

short = []
problematic = []
for x in w:
    intro_len = len(x.get("intro") or "")
    secs = x.get("sections") or []
    bullets_total = sum(len(s.get("bullets") or []) for s in secs)
    if intro_len < 30:
        short.append((x["issue"], intro_len, x["title"][:60], (x.get("intro") or "")[:50]))
    if bullets_total < 3 and not x.get("body_text"):
        problematic.append((x["issue"], x["title"][:60]))

print(f"전체 WF: {len(w)}")
print(f"intro 30자 미만: {len(short)}")
for s in short:
    print(f"  {s[0]}호 (len={s[1]}): {s[2]} | intro='{s[3]}'")

print()
# 좋은 샘플
print("=== 좋은 intro 샘플 ===")
for issue in [60, 58, 47, 12, 13]:
    wf = [x for x in w if x["issue"] == issue]
    if not wf: continue
    x = wf[0]
    print(f"  {issue}호 ({len(x['intro'])}자): {x['intro'][:120]}...")
