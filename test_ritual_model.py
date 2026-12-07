import unittest
from ritual_model import Ritual
class RitualTests(unittest.TestCase):
    def test_spatial_payment_and_completion(self):
        r=Ritual((16,16),15,34,34,("fire_source",)*12)
        bank={"mana":50,"stamina":50,"material":20};known={"fire_source"}
        self.assertFalse(r.start(12,r.center,0,bank,known))
        self.assertFalse(r.start(0,r.center,0,bank,known))
        for i,p in enumerate(r.nodes):
            t=10*i
            self.assertTrue(r.start(i,p,t,bank,known))
            self.assertFalse(r.update(p,t+4))
            self.assertTrue(r.update(p,t+5))
        self.assertTrue(r.start(12,r.center,120,bank,known))
        self.assertTrue(r.destroy(0))
        self.assertFalse(r.update(r.center,132));self.assertFalse(r.finished)
        self.assertEqual(r.spent,{"mana":30,"stamina":29,"material":14})
    def test_success_and_interrupt_price(self):
        r=Ritual((16,16),15,34,34,("fire_source",)*12)
        bank={"mana":60,"stamina":60,"material":20};known={"fire_source"}
        self.assertTrue(r.start(0,r.nodes[0],0,bank,known))
        self.assertFalse(r.update(r.center,1));self.assertEqual(bank["mana"],58)
        for i,p in enumerate(r.nodes):
            self.assertTrue(r.start(i,p,10*i+10,bank,known))
            self.assertTrue(r.update(p,10*i+15))
        self.assertTrue(r.start(12,r.center,140,bank,known))
        self.assertTrue(r.update(r.center,152));self.assertTrue(r.finished)
    def test_current_arena_cannot_fit(self):
        with self.assertRaises(ValueError):Ritual((15,9),15,30,18,("fire_source",)*12)
