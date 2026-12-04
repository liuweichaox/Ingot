import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from ingot_knowledge import Source,Evidence,Claim,Review,Snapshot,retrieve
from ingot_knowledge.storage import read_snapshot,write_snapshot

class KnowledgeTests(unittest.TestCase):
    def fixture(self):
        s=Source("Synthetic example","fixture:demo","1","synthetic")
        c=Claim("温度与响应存在示例关联","Synthetic temperature model","Not real experimental evidence",
                (Evidence(s.id,"rows 1–10","supports","Artificial example"),
                 Evidence(s.id,"rows 11–20","contradicts","Counterexample")),("温度","temperature"))
        return Snapshot((s,),(c,)),c

    def test_review_and_retrieval(self):
        a,c=self.fixture()
        self.assertEqual(retrieve(a,"temperature")["matches"],[])
        b=a.append_review(Review(c.id,"local reviewer","accepted","Scope reviewed"))
        self.assertNotEqual(a.id,b.id)
        self.assertEqual(a.status(c.id),"pending")
        hit=retrieve(b,"温度")["matches"][0]
        self.assertTrue(hit["synthetic_only"])
        self.assertEqual(len(hit["evidence"]),2)
        self.assertFalse(hit["external_verification"])
        d=b.append_review(Review(c.id,"local reviewer","withdrawn","Further evidence required"))
        self.assertEqual(retrieve(d,"temperature")["matches"],[])

    def test_missing_source_and_review(self):
        a,c=self.fixture()
        with self.assertRaises(ValueError):
            Snapshot((),(c,))
        with self.assertRaises(ValueError):
            a.append_review(Review("0"*64,"reviewer","accepted","Unknown"))
        s=a.sources[0]
        bad=Claim("claim","scope","limits",(Evidence(s.id,"p1","context","context only"),))
        with self.assertRaises(ValueError):
            Snapshot((s,),(bad,)).append_review(Review(bad.id,"reviewer","accepted","No support"))

    def test_integrity_and_no_overwrite(self):
        a,c=self.fixture()
        with TemporaryDirectory() as d:
            p=Path(d)/"snapshot.json"
            write_snapshot(p,a)
            self.assertEqual(read_snapshot(p),a)
            with self.assertRaises(FileExistsError):
                write_snapshot(p,a)
            p.write_bytes(p.read_bytes().replace(b"Synthetic example",b"Modified example"))
            with self.assertRaises(ValueError):
                read_snapshot(p)
