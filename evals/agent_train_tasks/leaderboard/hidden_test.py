import unittest
from ranking import sort_players, top

class Hidden(unittest.TestCase):
    def test_best_first(self):
        self.assertEqual(sort_players({"a": 1, "b": 3, "c": 2}), ["b", "c", "a"])

    def test_ties_are_alphabetical(self):
        self.assertEqual(sort_players({"zed": 5, "amy": 5, "bob": 9}), ["bob", "amy", "zed"])
        self.assertEqual(sort_players({"b": 0, "a": 0, "c": 0}), ["a", "b", "c"])

    def test_negative_scores(self):
        self.assertEqual(sort_players({"a": -5, "b": 0, "c": -1}), ["b", "c", "a"])

    def test_top(self):
        scores = {"a": 1, "b": 3, "c": 2}
        self.assertEqual(top(scores, 2), ["b", "c"])
        self.assertEqual(top(scores, 10), ["b", "c", "a"])

    def test_input_not_changed(self):
        scores = {"a": 1, "b": 3}
        sort_players(scores)
        self.assertEqual(scores, {"a": 1, "b": 3})
