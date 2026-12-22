import json
import unittest
from decimal import Decimal
from destination_contracts import (request_identity,distance_yards,tourcast_check,range_check,validate_register)

class Contracts(unittest.TestCase):
    def test_wrapper_dedup(self):
        a=request_identity("pgatourpy","pga_schedule",{"year":2026,"tour":"R"},"daily-2026-12-21")
        b=request_identity("pgatourR","schedule",{"tour":"R","year":"2026"},"daily-2026-12-21")
        self.assertEqual(a["key"],b["key"])
        self.assertTrue(a["network_owner"])
        self.assertFalse(b["network_owner"])
    def test_tourcast_owner(self):
        a=request_identity("pgatourR","pga_shot_details",{"tournament_id":"R2026001","player_id":"001","round":1,"include_radar":True},"snapshot")
        b=request_identity("pga_tourcast","shotDetailsV4Compressed",{"tournamentId":"R2026001","playerId":"001","round":1,"includeRadar":True},"snapshot")
        self.assertEqual(a["key"],b["key"])
        self.assertFalse(a["network_owner"])
        self.assertTrue(b["network_owner"])
    def test_invalid_alias(self):
        with self.assertRaises(ValueError):
            request_identity("pgatourpy","pga_shot_details",{"player_id":"1","playerId":"2"},"snapshot")
    def test_distance(self):
        self.assertEqual(distance_yards("3 ft 0 in."),Decimal(1))
        self.assertEqual(distance_yards("36 in"),Decimal(1))
        self.assertEqual(distance_yards("100 yds"),Decimal(100))
        with self.assertRaises(ValueError): distance_yards("100")
    def test_drop_not_scoring(self):
        p={"tournamentId":"R2026001","playerId":"001","round":1,"holes":[{"holeNumber":1,"score":"1","strokes":[{"strokeNumber":1,"strokeType":"STROKE","distance":"200 yds"},{"strokeNumber":1,"strokeType":"DROP","distance":"2 ft"}]}]}
        result=tourcast_check(p,"R2026001","001",1)
        self.assertEqual((result["raw_records"],result["ordinary_strokes"],result["non_scoring_or_other"]),(2,1,1))
        p["holes"][0]["score"]="2"
        with self.assertRaises(ValueError): tourcast_check(p,"R2026001","001",1)
    def test_practice_namespaced(self):
        p={"tournamentId":"R2026001","playerId":"001","sessionId":"2026-01-01","player":{"playerId":"001"},"rangeShots":[{"shotId":"a","shotNumber":1}]}
        self.assertEqual(range_check(p,"R2026001","001","2026-01-01")["external_session_id"],"R2026001:001:2026-01-01")
        p["rangeShots"].append({"shotId":"b","shotNumber":1})
        with self.assertRaises(ValueError): range_check(p,"R2026001","001","2026-01-01")
    def test_register_fail_closed(self):
        r={"routes":[{"source":"a","operation":"b","enabled":False,"blockers":["review"],"destinations":{"x.y":{"a":"source"}}}]}
        s={"tables":[{"name":"x.y","columns":[{"name":"a"}]}]}
        self.assertEqual(validate_register(r,s),1)
        r["routes"][0]["destinations"]["x.y"]["unknown"]="invalid"
        with self.assertRaises(ValueError): validate_register(r,s)
if __name__=="__main__": unittest.main()
