# per-scene cue sheet from timing.json -> cues.json (suspense reference approved 2027-01-02; key varied: 38/43/41)
import json
T = json.load(open("timing.json")); L = T["lines"]; tot = T["total"]; ch = {c["ch"]: c["start"] for c in T["chapters"]}
def first(scene, k=0): return [l for l in L if l["scene"] == scene][k]["start"]
cues = [
 {"type": "suspense", "start": 0.0, "dur": ch[1] - 0.2, "reveal": first("hook", 3) - 0.3, "key": 38},
 {"type": "suspense", "start": ch[1], "dur": first("bary", 2) - ch[1], "reveal": first("bary", 1) - 0.15, "key": 43},
 {"type": "calm", "start": first("bary", 2), "dur": ch[2] - first("bary", 2)},
 {"type": "wonder", "start": ch[2], "dur": first("animals") - ch[2]},
 {"type": "suspense", "start": first("animals"), "dur": ch[3] - first("animals"), "reveal": [l for l in L if l["scene"] == "animals"][-1]["start"] - 0.2, "key": 41},
 {"type": "home", "start": ch[3], "dur": first("tmyth", 2) - ch[3], "reveal": first("tmyth", 1) - ch[3]},
 {"type": "calm", "start": first("tmyth", 2), "dur": ch[4] - first("tmyth", 2)},
 {"type": "majestic", "start": ch[4], "dur": first("calendar") - ch[4], "storm": (4, 8), "reveal": first("eclipse", 2) - ch[4]},
 {"type": "wonder", "start": first("calendar"), "dur": ch[5] - first("calendar")},
 {"type": "suspense", "start": ch[5], "dur": first("payoff") - ch[5], "reveal": first("payoff") - ch[5] - 0.5, "key": 40},
 {"type": "home", "start": first("payoff"), "dur": first("question") - first("payoff"), "reveal": 6.0},
 {"type": "calm", "start": first("question"), "dur": tot - first("question")},
]
for c in cues: c["dur"] = round(c["dur"], 2); c["start"] = round(c["start"], 2)
json.dump(cues, open("cues.json", "w"), indent=1); print(len(cues), [ (c["type"], c["start"], c["dur"]) for c in cues])
