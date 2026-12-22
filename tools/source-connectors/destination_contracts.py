"""Dry-run destination checks. No networking, credentials, DB writes or scheduler."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from decimal import Decimal

# One logical upstream operation is owned by one adapter. R is parity/fallback
# only; golfastr's hosted ShotLink is a backfill source, not independent evidence.
PGA_OPERATIONS = {
    "schedule": "pgatourpy", "tournaments": "pgatourpy", "players": "pgatourpy",
    "leaderboard": "pgatourpy", "scorecard": "pgatourpy",
    "leaderboard_holes": "pgatourpy", "stats": "pgatourpy",
    "tee_times": "pgatourpy", "course_stats": "pgatourpy",
    "shot_details": "pga_tourcast",
}
ALIASES = {
    "pga_schedule": "schedule", "pga_tournaments": "tournaments",
    "pga_players": "players", "pga_leaderboard": "leaderboard",
    "pga_scorecard": "scorecard", "pga_leaderboard_holes": "leaderboard_holes",
    "pga_stats": "stats", "pga_tee_times": "tee_times",
    "pga_course_stats": "course_stats", "pga_shot_details": "shot_details",
    "shotDetailsV4Compressed": "shot_details",
}

def request_identity(source: str, operation: str, parameters: dict, window: str):
    """Pure request planning; all callers must share one atomic durable claim
    store in the future collector. No in-memory lock is advertised as durable."""
    op = ALIASES.get(operation, operation)
    if source in {"pgatourR", "pgatourpy", "pga_tourcast"}:
        if op not in PGA_OPERATIONS:
            raise ValueError("Unregistered PGA operation")
        upstream, owner = "pga_tour", PGA_OPERATIONS[op]
    elif source == "golfastr" and op in {"load_schedule", "load_leaderboard", "load_holes", "load_player_ids", "load_event_ids", "load_shots", "load_course_setup", "load_tee_times", "load_strokes_gained"}:
        upstream = "espn" if op in {"load_schedule","load_leaderboard","load_holes"} else "golfastr_hosted"
        owner = "golfastr"
    elif source == "pga_range_tracker" and op in {"event_index","player_session"}:
        upstream, owner = "pga_range", "pga_range_tracker"
    else:
        raise ValueError("Unknown source or operation")
    if not isinstance(window,str) or not window or not isinstance(parameters,dict):
        raise ValueError("Explicit acquisition window and parameter object required")
    # Canonicalize wrapper spellings. Preserve identities as strings.
    aliases = {"tournament_id":"tournamentId","player_id":"playerId","include_radar":"includeRadar"}
    normalized = {}
    for key,value in parameters.items():
        k = aliases.get(key,key)
        if k == "round" or (k == "year" and isinstance(value,str) and value.isdigit()):
            value = int(value)
        if k in {"tournamentId","playerId"}:
            value = str(value)
        if k in normalized and normalized[k] != value:
            raise ValueError("Conflicting alias values")
        normalized[k] = value
    # Require explicit default arguments on all adapters; a radar request cannot
    # accidentally duplicate a request with parameters omitted.
    if op == "shot_details":
        if set(normalized) != {"tournamentId","playerId","round","includeRadar"} or normalized["includeRadar"] is not True:
            raise ValueError("TOURCAST requires explicit identities and includeRadar=true")
    if op == "schedule" and upstream == "pga_tour":
        if set(normalized) != {"tour","year"}:
            raise ValueError("Schedule requires explicit tour and season")
    key = hashlib.sha256(json.dumps([upstream,op,normalized,window],sort_keys=True,
                                    separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return {"key":key,"upstream":upstream,"owner":owner,
            "network_owner":source == owner,"ingestion_enabled":False}

def distance_yards(display):
    """Parse explicitly tagged units, including putts in feet/inches."""
    if not isinstance(display,str):
        raise ValueError("Distance needs explicit units")
    value = display.strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:yds?\.?|yards?)", value, re.I)
    if m:
        return Decimal(m[1])
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*ft\.?(?:\s*(\d+(?:\.\d+)?)\s*in\.?)?", value, re.I)
    if m:
        return (Decimal(m[1])*12 + Decimal(m[2] or 0))/36
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*in\.?",value,re.I)
    if m:
        return Decimal(m[1])/36
    raise ValueError("Unknown distance unit; preserve original and quarantine")

def tourcast_check(payload,tournament,player,round_number):
    """Count score records separately from drops, enforce identity, detect collisions.
    Only an ordinary scoring stroke is a candidate for current shot schema."""
    if (payload.get("tournamentId"),str(payload.get("playerId")),payload.get("round")) != (tournament,player,round_number):
        raise ValueError("TOURCAST identity mismatch")
    holes=payload.get("holes")
    if not isinstance(holes,list) or not holes: raise ValueError("No holes")
    hole_keys=set(); stroke_keys=set(); ordinary=0; non_scoring=0; score_total=0
    distance_ok=0; distance_unknown=0; radar_count=0; raw_records=0
    for h in holes:
        number=h["holeNumber"]
        if type(number) is not int or not 1<=number<=18 or number in hole_keys:
            raise ValueError("Repeated/invalid hole; course and occurrence unresolved")
        hole_keys.add(number)
        score=str(h.get("score",""))
        if not score.isdigit() or int(score)<1:
            raise ValueError("Not a complete scoring sample")
        score_total+=int(score)
        ordinary_hole=0
        for s in h["strokes"]:
            raw_records+=1
            if s.get("strokeType")!="STROKE":
                non_scoring+=1
                continue
            n=s["strokeNumber"]; k=(number,n)
            if type(n) is not int or n<1 or k in stroke_keys:
                raise ValueError("Invalid or duplicate scoring stroke key")
            stroke_keys.add(k); ordinary+=1; ordinary_hole+=1
            try: distance_yards(s.get("distance")); distance_ok+=1
            except ValueError: distance_unknown+=1
            radar_count+=isinstance(s.get("radarData"),dict)
        if ordinary_hole!=int(score):
            raise ValueError("Scoring strokes do not reconcile; penalty/format review")
    return {"holes":len(hole_keys),"raw_records":raw_records,"ordinary_strokes":ordinary,
            "non_scoring_or_other":non_scoring,"hole_score_sum":score_total,
            "distance_parsed":distance_ok,"distance_unknown":distance_unknown,
            "radar_objects":radar_count,"ingestion_enabled":False}

def range_check(payload,tournament,player,session):
    """Range session identity is tournament+player+date, not date alone."""
    if (payload.get("tournamentId"),str(payload.get("playerId")),payload.get("sessionId"))!=(tournament,player,session):
        raise ValueError("Range identity mismatch")
    if not re.fullmatch(r"R\d{7}",tournament) or not player.isdigit():
        raise ValueError("Invalid provider IDs")
    if dt.date.fromisoformat(session).isoformat()!=session:
        raise ValueError("Invalid session date")
    if str(payload.get("player",{}).get("playerId"))!=player:
        raise ValueError("Nested player identity mismatch")
    ids=set(); numbers=set()
    for s in payload["rangeShots"]:
        n=s["shotNumber"]; sid=s["shotId"]
        if type(n) is not int or n<1 or n in numbers or not isinstance(sid,str) or not sid or sid in ids:
            raise ValueError("Duplicate or invalid range shot identity")
        ids.add(sid); numbers.add(n)
    if not numbers: raise ValueError("Empty range session")
    return {"external_session_id":f"{tournament}:{player}:{session}","shots":len(numbers),
            "unique_provider_shot_ids":len(ids),"ingestion_enabled":False}

def validate_register(register, schema):
    """Ensure every named destination exists in supplied live schema; unknown
    columns and empty mappings are explicit blocked/raw-only contracts."""
    columns={t["name"]:{c["name"] for c in t["columns"]} for t in schema["tables"]}
    seen=set()
    for route in register["routes"]:
        k=(route["source"],route["operation"])
        if k in seen or route["enabled"] is not False or not route["blockers"]:
            raise ValueError(f"Unsafe or duplicate route: {k}")
        seen.add(k)
        for target,fields in route["destinations"].items():
            if target not in columns or not fields or not set(fields)<=columns[target]:
                raise ValueError(f"Unknown destination {target}: {k}")
    return len(seen)
