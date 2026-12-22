"""Validate the private register offline. Never writes to PostgreSQL."""
import argparse
import json
from pathlib import Path
import re

def validate(reg):
    errors=[]
    schema=reg["schema"]
    tables={t["name"]:t for t in schema["tables"]}
    jobs={j["job"]:j for j in reg["schedules"]}
    if len(tables)!=len(schema["tables"]): errors.append("Duplicate table")
    if len(jobs)!=len(reg["schedules"]): errors.append("Duplicate job")
    seen=set()
    for m in reg["mappings"]:
        if m["source"] in seen: errors.append("Duplicate source "+m["source"])
        seen.add(m["source"])
        if m["job"] not in jobs: errors.append("Unknown job "+m["job"])
        if m["enabled"]: errors.append("Draft source enabled "+m["source"])
        if not m["blockers"]: errors.append("Unreviewed source without blockers "+m["source"])
        for t in m["targets"]:
            if t not in tables: errors.append("Unknown target "+t)
        for f in m["field_candidates"]:
            t, col=f["destination"].rsplit(".",1)
            if t not in m["targets"] or col not in {x["name"] for x in tables.get(t,{}).get("columns",[])}: errors.append("Invalid destination "+f["destination"])
            if f["approved"]: errors.append("Unvalidated field approved "+f["source_path"])
    for t in tables.values():
        for c in t["constraints"]:
            if c["type"]=="f":
                match=re.search(r'REFERENCES\s+([\w.]+)',c["definition"])
                if not match or match[1] not in tables:
                    errors.append("Unresolved FK "+t["name"]+" "+c["definition"])
    if any(j["enabled"] or j["timezone"]!="America/Detroit" for j in jobs.values()): errors.append("Invalid draft schedule")
    return errors

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("register",type=Path); args=p.parse_args()
    reg=json.loads(args.register.read_text());errors=validate(reg)
    if errors:
        print("\n".join(errors));raise SystemExit(1)
    print("PASS — target tables/columns, foreign keys, job references and disabled draft gates")
