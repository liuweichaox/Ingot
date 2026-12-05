import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from ingot_core.artifacts import Capability,envelope
from ingot_core.registry import Registry
from ingot_runtime.execution import Runner,Task,Plan

CAP=Capability("test.local","1","in","out",())
def task(name,deps=()):
    return Task(name,CAP.identifier,CAP.version,CAP.input_schema,CAP.output_schema,deps)

class RuntimeTests(unittest.TestCase):
    def test_registry_and_plan_rejection(self):
        r=Registry()
        r.register(CAP,lambda i,d:None)
        with self.assertRaises(ValueError):
            r.register(CAP,lambda i,d:None)
        r.seal()
        with self.assertRaises(ValueError):
            r.resolve("test.local","2","in","out")
        with self.assertRaises(ValueError):
            r.resolve("test.local","1","wrong","out")
        with self.assertRaises(ValueError):
            Plan((task("a",("b",)),task("b")),3)

    def test_checkpoint_resume_and_budget(self):
        calls=[]
        def handler(i,d):
            calls.append(len(d))
            if len(calls)==2:
                raise ValueError("synthetic failure")
            return envelope(CAP,i,{},{"dependencies":len(d)},{})
        r=Registry()
        r.register(CAP,handler)
        r.seal()
        with TemporaryDirectory() as d:
            path=Path(d)/"run.db"
            p=Plan((task("a"),task("b",("a",))),3)
            runner=Runner(path,r)
            self.assertEqual(runner.run(p,{"x":1})["status"],"task_failed")
            runner.close()
            runner=Runner(path,r)
            self.assertEqual(runner.run(p,{"x":1})["status"],"completed")
            self.assertEqual(runner.run(p,{"x":1})["status"],"completed")
            self.assertEqual(calls,[0,1,1])
            runner.close()
            runner=Runner(path,r)
            self.assertEqual(runner.run(Plan(p.tasks,1),{"x":2})["status"],"budget_exhausted")
            runner.close()

    def test_interruption_not_retried(self):
        def interrupt(i,d):
            raise KeyboardInterrupt()
        r=Registry()
        r.register(CAP,interrupt)
        r.seal()
        with TemporaryDirectory() as d:
            runner=Runner(Path(d)/"run.db",r)
            p=Plan((task("a"),),2)
            with self.assertRaises(KeyboardInterrupt):
                runner.run(p,{})
            self.assertEqual(runner.run(p,{})["status"],"interrupted_or_active")
            runner.close()

    def test_interruption_takes_precedence_over_exhausted_budget(self):
        calls=[]
        def interrupt(i,d):
            calls.append(1)
            raise KeyboardInterrupt()
        r=Registry()
        r.register(CAP,interrupt)
        r.seal()
        with TemporaryDirectory() as d:
            path=Path(d)/"run.db"
            p=Plan((task("a"),),1)
            runner=Runner(path,r)
            with self.assertRaises(KeyboardInterrupt):
                runner.run(p,{})
            runner.close()
            runner=Runner(path,r)
            try:
                self.assertEqual(runner.run(p,{})["status"],"interrupted_or_active")
                self.assertEqual(calls,[1])
                self.assertEqual(runner.db.execute("SELECT state FROM attempts").fetchall(),[("running",)])
            finally:
                runner.close()

    def test_corrupted_manifest_blocks_checkpoint_reuse(self):
        calls=[]
        def handler(i,d):
            calls.append(1)
            return envelope(CAP,i,{},{"ok":True},{})
        r=Registry()
        r.register(CAP,handler)
        r.seal()
        with TemporaryDirectory() as d:
            path=Path(d)/"run.db"
            p=Plan((task("a"),),2)
            runner=Runner(path,r)
            try:
                result=runner.run(p,{"x":1})
                self.assertEqual(result["status"],"completed")
                runner.db.execute("UPDATE runs SET manifest=? WHERE id=?",("{}",result["run_id"]))
            finally:
                runner.close()
            runner=Runner(path,r)
            try:
                with self.assertRaisesRegex(ValueError,"Run manifest integrity mismatch"):
                    runner.run(p,{"x":1})
                self.assertEqual(calls,[1])
            finally:
                runner.close()

    def test_valid_artifact_from_another_task_is_rejected(self):
        import json
        def handler(i,d):
            return envelope(CAP,i,{},{"dependencies":len(d)},{})
        r=Registry()
        r.register(CAP,handler)
        r.seal()
        with TemporaryDirectory() as d:
            runner=Runner(Path(d)/"run.db",r)
            try:
                p=Plan((task("a"),task("b",("a",))),2)
                result=runner.run(p,{})
                self.assertEqual(result["status"],"completed")
                runner.db.execute("UPDATE attempts SET artifact=? WHERE run_id=? AND task='b'",(json.dumps(result["results"]["a"]),result["run_id"]))
                with self.assertRaisesRegex(ValueError,"Checkpoint task binding mismatch"):
                    runner.run(p,{})
            finally:
                runner.close()

    def test_checkpoint_write_failure_is_not_retryable_handler_failure(self):
        import sqlite3
        calls=[]
        def handler(i,d):
            calls.append(1)
            return envelope(CAP,i,{},{"ok":True},{})
        r=Registry()
        r.register(CAP,handler)
        r.seal()
        with TemporaryDirectory() as d:
            path=Path(d)/"run.db"
            p=Plan((task("a"),),2)
            runner=Runner(path,r)
            try:
                runner.db.execute("CREATE TRIGGER reject_binding BEFORE INSERT ON checkpoint_bindings BEGIN SELECT RAISE(ABORT,'synthetic write failure'); END")
                with self.assertRaises(sqlite3.IntegrityError):
                    runner.run(p,{})
                self.assertEqual(runner.db.execute("SELECT state,artifact FROM attempts").fetchall(),[("running",None)])
                self.assertEqual(runner.db.execute("SELECT COUNT(*) FROM checkpoint_bindings").fetchone()[0],0)
            finally:
                runner.close()
            runner=Runner(path,r)
            try:
                self.assertEqual(runner.run(p,{})["status"],"interrupted_or_active")
                self.assertEqual(calls,[1])
            finally:
                runner.close()

    def test_concurrent_runners_do_not_duplicate_active_task(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        entered=Event()
        release=Event()
        calls=[]
        def handler(i,d):
            calls.append(1)
            entered.set()
            if not release.wait(10):
                raise RuntimeError("test synchronization timeout")
            return envelope(CAP,i,{},{"ok":True},{})
        r=Registry()
        r.register(CAP,handler)
        r.seal()
        with TemporaryDirectory() as d:
            path=Path(d)/"run.db"
            p=Plan((task("a"),),2)
            def run():
                runner=Runner(path,r)
                try:
                    return runner.run(p,{})
                finally:
                    runner.close()
            with ThreadPoolExecutor(max_workers=2) as pool:
                first=pool.submit(run)
                try:
                    self.assertTrue(entered.wait(10))
                    second=pool.submit(run).result(timeout=15)
                    self.assertEqual(second["status"],"interrupted_or_active")
                    self.assertEqual(calls,[1])
                finally:
                    release.set()
                self.assertEqual(first.result(timeout=15)["status"],"completed")
            self.assertEqual(run()["status"],"completed")
            self.assertEqual(calls,[1])
            runner=Runner(path,r)
            try:
                self.assertEqual(runner.db.execute("SELECT number,state FROM attempts").fetchall(),[(1,"completed")])
                self.assertEqual(runner.db.execute("SELECT COUNT(*) FROM checkpoint_bindings").fetchone()[0],1)
            finally:
                runner.close()

    def test_operator_recovery_is_explicit_audited_and_budgeted(self):
        calls=[]
        def handler(i,d):
            calls.append(1)
            if len(calls) in (1,3):
                raise KeyboardInterrupt()
            return envelope(CAP,i,{},{"ok":True},{})
        r=Registry()
        r.register(CAP,handler)
        r.seal()
        with TemporaryDirectory() as d:
            runner=Runner(Path(d)/"run.db",r)
            try:
                for budget in (2,1):
                    p=Plan((task("a"),),budget)
                    with self.assertRaises(KeyboardInterrupt):
                        runner.run(p,{})
                    blocked=runner.run(p,{})
                    run_id=blocked["run_id"]
                    self.assertEqual(blocked["status"],"interrupted_or_active")
                    with self.assertRaises(ValueError):
                        runner.authorize_retry(run_id,1,operator="operator",reason="checked")
                    runner.authorize_retry(run_id,1,operator="operator",reason="checked",confirmed_stopped=True)
                    with self.assertRaises(ValueError):
                        runner.authorize_retry(run_id,1,operator="operator",reason="checked",confirmed_stopped=True)
                    self.assertEqual(runner.db.execute("SELECT operator,reason FROM recovery_decisions WHERE run_id=?",(run_id,)).fetchone(),("operator","checked"))
                    self.assertEqual(runner.run(p,{})["status"],"completed" if budget==2 else "budget_exhausted")
                self.assertEqual(calls,[1,1,1])
            finally:
                runner.close()
