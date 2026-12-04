import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from ingot_data.table import Variable, Schema, load_table, read_schema
from ingot_compute.profile import summarize, associations
from ingot_scientist.profile import profile_table

class TableTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.schema=Schema("id",(Variable("temp","degC",minimum=0,maximum=100),Variable("pressure","kPa"),Variable("response","1","response")))

    def file(self,name,content):
        p=self.root/name
        p.write_text(content,encoding="utf-8")
        return p

    def test_quality_and_lineage(self):
        p=self.file("a.csv","id,temp,pressure,response\na,20,100,2\nb,,101,3\nc,120,NaN,4\nd,30,102,5\n")
        table=load_table(p,self.schema)
        self.assertEqual(table.profile()["temp"]["usable"],2)
        self.assertEqual(table.profile()["temp"]["out_of_range"],1)
        self.assertEqual(table.profile()["pressure"]["invalid_numeric"],1)
        self.assertEqual(table.issues[0].record,2)
        self.assertEqual(table.snapshot_id,load_table(p,self.schema).snapshot_id)
        changed=Schema("id",(Variable("temp","K"),*self.schema.variables[1:]))
        self.assertNotEqual(table.snapshot_id,load_table(p,changed).snapshot_id)

    def test_duplicate_ids(self):
        p=self.file("a.csv","id,temp,pressure,response\na,20,100,2\na,21,101,3\n")
        with self.assertRaises(ValueError):
            load_table(p,self.schema)

    def test_schema_validation(self):
        with self.assertRaises(ValueError):
            Variable("x","",minimum=0)
        with self.assertRaises(ValueError):
            Variable("x","1",minimum=2,maximum=1)
        with self.assertRaises(ValueError):
            read_schema(self.file("schema.json",'{"version":"1","version":"1","observation_id":"id","variables":[]}'))

    def test_profile_pairwise_denominators(self):
        p=self.file("a.csv","id,temp,pressure,response\na,20,100,2\nb,,101,3\nc,22,102,4\nd,23,103,5\ne,24,104,6\n")
        t=load_table(p,self.schema)
        r=profile_table(t,summarize,associations)
        self.assertEqual(r["summaries"]["temp"]["n"],4)
        self.assertEqual(r["summaries"]["response"]["mean"],4)
        self.assertEqual([a["n"] for a in r["associations"]],[4,4,5])
        self.assertTrue(all("ci95" not in a for a in r["associations"]))
        json.dumps(r,allow_nan=False)

    def test_empty_summary(self):
        self.assertIsNone(summarize([]).mean)
        self.assertIsNone(summarize([1]).sample_sd)

if __name__=="__main__":
    unittest.main()
