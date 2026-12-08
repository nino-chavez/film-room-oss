import json, numpy as np, cv2
from pathlib import Path

FIRES = json.load(open("experiments/exp4-action-tagging/derived/detector-fires.json"))
EV = json.load(open("experiments/exp4-action-tagging/derived/evidence.json"))
TR = Path("data/analysis/bell-pepper-2026/tracks")
PROX = Path("data/proxies/bell-pepper-2026")

# camera_issues fires, ordered verified-first then by jitter desc
verified = {"C1821","C1823"}
fires = [c for c in FIRES if FIRES[c]["camera_issues"]["fires"]]
fires.sort(key=lambda c: (c not in verified, -EV[c]["jitter"]))
pick = fires[:8]

tiles = []
for c in pick:
    d = np.load(TR/f"{c}.npz")
    focus = d["focus"]; stride=int(d["stride"])
    fi = int(np.argmin(focus))          # blurriest sampled frame
    cap = cv2.VideoCapture(str(PROX/f"{c}.mp4"))
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi*stride); ok,fr = cap.read(); cap.release()
    if not ok: continue
    fr = cv2.resize(fr,(180,320))
    tag = "GT" if c in verified else "uv"
    txt=f"{c} {tag} j{EV[c]['jitter']:.1f} f{int(EV[c]['focus_min'])}"
    cv2.rectangle(fr,(0,0),(180,16),(0,0,0),-1)
    cv2.putText(fr,txt,(2,12),cv2.FONT_HERSHEY_SIMPLEX,0.32,(255,255,255),1)
    tiles.append(fr)
row1=np.hstack(tiles[:4]); row2=np.hstack(tiles[4:8])
cv2.imwrite("/private/tmp/claude-501/-Users-operator-Workspace-dev-wip/4fef2992-f24d-4889-92cb-37310293aed1/scratchpad/camera_issues_spot.png",
            np.vstack([row1,row2]))
print("wrote montage; clips:", pick)
