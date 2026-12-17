import sys,os,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from server import handle,wiki_contradictions,seat_route,tab_balance
class T(unittest.TestCase):
    def test_list(self): self.assertEqual(len(handle({"method":"tools/list","id":1})["result"]["tools"]),4)
    def test_contra(self):
        r=wiki_contradictions({"a":"peak was $35K mcap.","b":"peak was $1.5K mcap.","c":"peak was $35000 mcap."})
        self.assertTrue(r["contradictions"])
    def test_no_false(self):
        self.assertEqual(wiki_contradictions({"a":"peak $35K.","b":"peak $35000."})["contradictions"],[])
    def test_route(self): self.assertEqual(seat_route("code")["seat"],"code"); self.assertIn("error",seat_route("nope"))
    def test_tab(self): self.assertEqual(tab_balance({"deposited":10,"charged":3})["balance"],7)
if __name__=="__main__": unittest.main()
