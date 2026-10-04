import unittest
from types import SimpleNamespace
from scripts.ming_sdpa_compat import wrap_sdpa


class MingCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.state = dict(calls=0)
        self.observed = []
        def original(*args,**kwargs):
            self.observed.append((args,kwargs))
            return 'unchanged result'
        self.wrapped = wrap_sdpa(original,self.state)
        self.tensor = SimpleNamespace(shape=(1,4,8,16))

    def test_false_gqa_preserves_all_other_arguments(self):
        result = self.wrapped(self.tensor,self.tensor,self.tensor,enable_gqa=False,scale=.5,is_causal=True)
        self.assertEqual(result,'unchanged result')
        self.assertEqual(self.observed[0][1],dict(scale=.5,is_causal=True))
        self.assertEqual(self.state['calls'],1)

    def test_enabled_gqa_is_not_silently_dropped(self):
        with self.assertRaises(ValueError): self.wrapped(self.tensor,self.tensor,self.tensor,enable_gqa=True)
        self.assertEqual(self.state['calls'],0)

    def test_unequal_heads_rejected(self):
        other = SimpleNamespace(shape=(1,2,8,16))
        with self.assertRaises(ValueError): self.wrapped(self.tensor,other,other)


if __name__ == '__main__': unittest.main()
