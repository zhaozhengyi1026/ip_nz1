import unittest
from scripts.audit_unused_prompt_components import components


class PromptComponentsTests(unittest.TestCase):
    def test_transitive_membership(self):
        self.assertEqual(components(['a','b','c','d'], [('a','b'),('b','c')]), [['a','b','c'],['d']])

    def test_order_and_singletons(self):
        self.assertEqual(components(['c','a','b'], []), [['a'],['b'],['c']])

    def test_cycles(self):
        self.assertEqual(components(['a','b','c'], [('a','b'),('b','c'),('c','a')]), [['a','b','c']])
