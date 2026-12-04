import unittest
import tempfile
from pathlib import Path
from ingot_runtime.campaign import Store
from ingot_scientist.campaign import start,remaining
class CampaignTests(unittest.TestCase):
    def test_state_and_transaction(self):
        s=start("snapshot","schema",{"direction":"maximize"},20,2,"synthetic",100)
        self.assertEqual(remaining(s),20)
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/"campaign.db")
            sha=store.append(None,s,b"data")
            self.assertEqual(store.current(),(sha,s,b"data"))
            with self.assertRaises(ValueError):
                store.append(None,s,b"other")
            store.db.execute("UPDATE campaign_events SET dataset=?",(b"tampered",))
            with self.assertRaises(ValueError):
                store.current()
            store.close()
    def test_invalid_limits(self):
        with self.assertRaises(ValueError):
            start("s","s",{"direction":"maximize"},0,2,"synthetic",1)
