"""Bounded manual source probes; returned records are never published or loaded.
To perform production ingestion, first approve mappings, lineage and storage.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from urllib.request import Request, urlopen

RANGE_BASE = "https://data-api.pgatour.com/scoring/tcotr/"
MAX_BYTES = 16 * 1024 * 1024

def tournament_id(value):
    if not re.fullmatch(r"[RSHY]\d{7}", value):
        raise argparse.ArgumentTypeError("Use provider tournament identity, e.g. R2026011")
    return value

def player_id(value):
    if not re.fullmatch(r"\d{1,12}", value):
        raise argparse.ArgumentTypeError("Player ID must be a numeric string, never a name")
    return value

def session_date(value):
    try:
        return dt.date.fromisoformat(value).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError("Session date must be YYYY-MM-DD") from None

def request_range(tournament, player=None, session=None):
    if not tournament.startswith("R"):
        raise ValueError("Range probe supports PGA TOUR events only")
    if (player is None) != (session is None):
        raise ValueError("Pass both player ID and session date for a session probe")
    url = RANGE_BASE + tournament
    if player:
        url += "/player/" + player + "/" + session
    with urlopen(Request(url,headers={"Accept":"application/json"}),timeout=25) as response:
        data = response.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            raise ValueError("Response exceeded probe size limit")
        payload=json.loads(data)
        if not isinstance(payload,dict):
            raise ValueError("Expected object response")
        if payload.get("tournamentId")!=tournament:
            raise ValueError("Tournament identity mismatch or absent")
        if player and str(payload.get("playerId"))!=player:
            raise ValueError("Player identity mismatch or absent")
        if session and str(payload.get("sessionId",payload.get("sessionDate")))!=session:
            raise ValueError("Session identity mismatch or absent")
        return {"source":"pga_range_tracker","http_status":response.status,"tournament_id":tournament,
                "player_id":player,"session_date":session,"size_bytes":len(data),
                "sha256":hashlib.sha256(data).hexdigest(),
                "array_counts":{k:len(v) for k,v in payload.items() if isinstance(v,list)}}

def inspect_frame(frame,source,request):
    # These packages return transformed dataframes rather than raw HTTP responses.
    columns=list(frame.columns)
    fields={}
    for key,expected,choices in request:
        found=next((c for c in choices if c in columns),None)
        fields[key]={"column":found,"matched":bool(found is not None and len(frame)>0 and
                    frame[found].dropna().astype(str).eq(str(expected)).all() and frame[found].notna().all())}
    return {"source":source,"rows":len(frame),"columns":columns,"identity":fields,
            "identity_verified":bool(fields and all(v["matched"] for v in fields.values()))}

def python_probe(source,tournament,player,round_number):
    import pgatourpy as pga
    if source=="pgatourpy":
        frame=pga.pga_tournaments(tournament)
        return inspect_frame(frame,source,[("tournament_id",tournament,["tournament_id","id"])])
    if player is None:
        raise ValueError("TOURCAST probe requires player ID")
    # Use the pinned client's raw GraphQL helper: its dataframe drops provider identity.
    from pgatourpy.client import graphql_request, decompress_payload
    raw=graphql_request("shotDetailsV4Compressed",{"tournamentId":tournament,"playerId":player,
                                                     "round":round_number,"includeRadar":True})
    wrapper=raw["shotDetailsV4Compressed"]
    payload=decompress_payload(wrapper["payload"])
    if not isinstance(payload,dict):
        raise ValueError("Expected decompressed object")
    verified=(payload.get("tournamentId")==tournament and str(payload.get("playerId"))==player
              and payload.get("round")==round_number and payload.get("id")==wrapper.get("id"))
    holes=payload.get("holes",[])
    return {"source":"pga_tourcast","identity_verified":verified,"hole_count":len(holes),
            "stroke_count":sum(len(h.get("strokes",[])) for h in holes),
            "wrapper_id":wrapper.get("id"),"payload_sha256":hashlib.sha256(wrapper["payload"].encode()).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",choices=["pgatourpy","pga_tourcast","pga_range_tracker"])
    p.add_argument("--tournament",required=True,type=tournament_id)
    p.add_argument("--player",type=player_id)
    p.add_argument("--session",type=session_date)
    p.add_argument("--round",type=int,choices=[1,2,3,4],default=1)
    args=p.parse_args()
    try:
        result=(request_range(args.tournament,args.player,args.session) if args.source=="pga_range_tracker"
                else python_probe(args.source,args.tournament,args.player,args.round))
        print(json.dumps(result,indent=2))
        if result.get("identity_verified") is False:
            return 2
        return 0
    except Exception as exc:
        print(json.dumps({"source":args.source,"status":"failed","error_type":type(exc).__name__}),file=sys.stderr)
        return 1
if __name__=="__main__":
    raise SystemExit(main())
