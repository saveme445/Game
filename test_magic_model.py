import unittest
from magic_model import faith_components, miracle_probability, miracle_peak, seal_amplification, seal_integrity, opposing_multiplier


class MagicModelTests(unittest.TestCase):
    def test_faith_linear_and_tested_cubic(self):
        base=.001
        self.assertAlmostEqual(miracle_probability(0,1,1)[0],.35)
        self.assertAlmostEqual(miracle_probability(0,1,0)[0],base+.349*.60)
        self.assertAlmostEqual(miracle_probability(0,0,1)[0],base)
        self.assertLess(miracle_probability(0,1,.99)[0],.35)
        self.assertAlmostEqual(miracle_probability(0,.5,1)[0]-base,.349*.5)
        self.assertAlmostEqual(miracle_probability(0,1,.5)[0]-base,.349*(.60+.40*.5**3))

    def test_faith_components(self):
        bonus, multiplier = faith_components(1, 0)
        self.assertAlmostEqual(bonus, .6)
        self.assertAlmostEqual(multiplier, 1)
        bonus, multiplier = faith_components(1, 1)
        self.assertAlmostEqual(multiplier, 5/3)
        self.assertAlmostEqual(bonus * multiplier, 1)
        self.assertAlmostEqual(faith_components(.5, .5)[0], .3)
        self.assertAlmostEqual(faith_components(.5, .5)[1], 1+(2/3)*.5**3)

    def test_item_cap_and_luck(self):
        self.assertAlmostEqual(miracle_probability(0,1,1,1)[0],.60)
        self.assertAlmostEqual(miracle_probability(1,1,1,1)[0],0)
        self.assertLess(miracle_probability(.5,1,1,1)[0],.60)

    def test_peak(self):
        self.assertAlmostEqual(miracle_peak(0,1,1,1,1),5000)
        self.assertAlmostEqual(miracle_peak(0,0,0,0,0),50.01)

    def test_seal(self):
        self.assertAlmostEqual(seal_amplification(1),1)
        self.assertAlmostEqual(seal_amplification(3),10)
        self.assertAlmostEqual(seal_integrity(100,3),90)
        self.assertEqual(opposing_multiplier("seal","divinity"),3)
        self.assertEqual(opposing_multiplier("divinity","seal"),3)
        self.assertEqual(opposing_multiplier("seal","seal"),1)
        self.assertEqual(opposing_multiplier("seal","body"),1)
        self.assertEqual(opposing_multiplier("divinity","ordinary"),1)
        self.assertEqual(900 / (10 * opposing_multiplier("seal","divinity")),30)
        with self.assertRaises(ValueError): seal_amplification(6)
        with self.assertRaises(ValueError): miracle_probability(0,2,1)
        with self.assertRaises(ValueError): seal_integrity(float("nan"),3)


if __name__=="__main__":
    unittest.main()
