import unittest
import numpy as np
from drift import Bank,Config,Selector,SCENARIOS,circuit,matcher,schedule

class Tests(unittest.TestCase):
    def test_noiseless_both_bases(self):
        for d in (3,5):
            for basis in ('x','z'):
                c=circuit(d,basis,[0,0,0,0]); x,y=c.compile_detector_sampler(seed=45).sample(100,separate_observables=True)
                self.assertFalse(x.any());self.assertFalse(y.any())
    def test_causal_selection(self):
        s=Selector(Config('window',2))
        self.assertEqual(s.choose(),0)
        s.observe([0,4,1,2]);self.assertEqual(s.choose(),1)
        s.observe([0,0,10,0]);self.assertEqual(s.choose(),2)
        self.assertEqual(s.choose(),2) # choose does not consume or update data
    def test_invalid(self):
        for p in ([np.nan,0,0,0],[-.1,0,0,0],[.9,0,0,0]):
            with self.assertRaises(ValueError): circuit(3,'z',p)
        with self.assertRaises(ValueError): Selector(Config('window',2)).observe([np.nan]*4)
    def test_schedule_and_validation_separation(self):
        for name in SCENARIOS:
            self.assertEqual(schedule(name,128).shape,(128,4))
        self.assertFalse(np.array_equal(schedule('abrupt',128),schedule('abrupt',128,True)))
    def test_bank_is_label_free_and_consistent(self):
        bank=Bank(3,'z',3000);x,y=bank.circuits[0].compile_detector_sampler(seed=987).sample(500,separate_observables=True)
        self.assertEqual(bank.score(x).shape,(4,))
        self.assertEqual(bank.predictions(x).shape,(4,500))
        np.testing.assert_array_equal(bank.predictions(x)[0],matcher(bank.circuits[0]).decode_batch(x)[:,0])
    def test_reset(self):
        s=Selector(Config('change_window',.02))
        for _ in range(12):s.observe([2,0,0,0])
        for _ in range(2):s.observe([0,3,0,0])
        self.assertEqual(s.choose(),1);self.assertGreater(s.resets,0)

if __name__=='__main__':unittest.main()
