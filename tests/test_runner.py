import unittest,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from runner import run_checks,validate_code,public_task
class RepairTests(unittest.TestCase):
 def setUp(self):self.tasks=json.loads((ROOT/'data/tasks.json').read_text())
 def test_original_fault_detected(self):
  t=next(t for t in self.tasks if t['id']=='R03');self.assertFalse(run_checks(t['buggy'],t)['passed'])
 def test_repair_correctness(self):
  for row in json.loads((ROOT/'evidence/results.json').read_text()):
   t=next(t for t in self.tasks if t['id']==row['id'])
   self.assertTrue(run_checks(row['finalCode'],t)['passed']);self.assertTrue(run_checks(row['finalCode'],t,True)['passed'])
 def test_policy_rejects_import(self):
  with self.assertRaises(ValueError):validate_code('import os')
 def test_policy_rejects_file_access(self):
  with self.assertRaises(ValueError):validate_code('def f():\n    return open("a")')
 def test_hidden_checks_not_public(self):
  for t in self.tasks:
   self.assertNotIn('heldout',public_task(t));self.assertNotIn('exceptionHeldout',public_task(t))
 def test_invalid_candidate_fails_closed(self):
  result=run_checks('def broken(',self.tasks[0]);self.assertFalse(result['passed']);self.assertIn('candidate_rejected',result['stderr'])
 def test_timeout_stops_run(self):
  self.assertFalse(run_checks('def shipping(total):\n    while True: pass',next(t for t in self.tasks if t['id']=='R03'))['passed'])
 def test_controlled_feedback_is_separate(self):
  r=json.loads((ROOT/'evidence/controlled-recovery.json').read_text());self.assertFalse(r['before']['passed']);self.assertTrue(r['after']['passed']);self.assertTrue(r['heldout']['passed']);self.assertEqual(r['kind'],'known_original_fault_not_model_failure')
if __name__=='__main__':unittest.main()
