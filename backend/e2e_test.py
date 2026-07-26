"""End-to-end: post a real film through the whole pipeline."""
import json
import sys
from pathlib import Path

import httpx

SAMPLES = Path(__file__).resolve().parent.parent / "assets" / "samples"
img = SAMPLES / (sys.argv[1] if len(sys.argv) > 1 else "fibrosis_2.png")

# Scenario 2 flips this to prior-TB-treated; scenario 1 leaves the record empty.
record = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
symptoms = {"cough": True, "weightloss": True}

print(f"film: {img.name}   record: {record or 'none'}\n")

with httpx.stream(
    "POST",
    "http://127.0.0.1:8000/api/screen",
    files={"image": (img.name, img.read_bytes(), "image/png")},
    data={
        "symptoms": json.dumps(symptoms),
        "record": json.dumps(record),
        "patient": json.dumps({"ref": "E2E", "age": 34, "sex": "M", "union": "Test"}),
    },
    timeout=300,
) as r:
    for line in r.iter_lines():
        if not line.strip():
            continue
        evt = json.loads(line)
        if "stage" in evt:
            print(f"  [{evt['state']:6s}] {evt['stage']:10s} {evt.get('ms', 0)/1000:.1f}s"
                  + (f"  {evt.get('message')}" if evt.get("message") else ""))
        elif "error" in evt:
            print("ERROR:", evt["error"])
        else:
            res = evt["result"]
            print("\n" + "=" * 60)
            print("BAND        :", res.get("band"))
            print("CONCORDANCE :", res.get("concordance"))
            print("NEXT TEST   :", res.get("next_test"))
            print("\nEN :", (res.get("reasoning_en") or "")[:400])
            print("\nBN :", (res.get("reasoning_bn") or "")[:400])
            print("\nMODIFIERS   :", res.get("record_modifiers"))
            print("DIFFERENTIAL:")
            for d in res.get("differential", []):
                print(f"   {d.get('likelihood',''):9s} {d.get('condition','')}")
            print("\nREADER B    :", (res.get("gemma_visual_read") or "")[:300])
