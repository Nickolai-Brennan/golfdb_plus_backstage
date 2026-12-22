import unittest
from unittest.mock import patch
from probe import tournament_id,player_id,session_date,python_probe
import argparse
import pandas as pd

class ProbeTest(unittest.TestCase):
    def test_identity_validation(self):
        self.assertEqual(tournament_id("R2026011"),"R2026011")
        self.assertEqual(player_id("057366"),"057366")
        self.assertEqual(session_date("2026-03-09"),"2026-03-09")
        for value in ["http://example.com","R123","../../etc/passwd"]:
            with self.assertRaises(argparse.ArgumentTypeError):tournament_id(value)
        with self.assertRaises(argparse.ArgumentTypeError):session_date("2026-02-30")
    def test_pga_identity(self):
        with patch("pgatourpy.pga_tournaments",return_value=pd.DataFrame({"id":["R2026011"]})):
            self.assertTrue(python_probe("pgatourpy","R2026011",None,1)["identity_verified"])
        with patch("pgatourpy.pga_tournaments",return_value=pd.DataFrame({"id":["R9999001"]})):
            self.assertFalse(python_probe("pgatourpy","R2026011",None,1)["identity_verified"])
    def test_raw_tourcast_identity(self):
        d={"shotDetailsV4Compressed":{"id":"sample","payload":"fixture"}}
        payload={"id":"sample","tournamentId":"R2026011","playerId":"57366","round":1,
                 "holes":[{"strokes":[{}]}]}
        with patch("pgatourpy.client.graphql_request",return_value=d),patch("pgatourpy.client.decompress_payload",return_value=payload):
            r=python_probe("pga_tourcast","R2026011","57366",1)
            self.assertTrue(r["identity_verified"])
            self.assertEqual(r["stroke_count"],1)
            self.assertFalse(python_probe("pga_tourcast","R2026011","40098",1)["identity_verified"])
if __name__=="__main__":unittest.main()
