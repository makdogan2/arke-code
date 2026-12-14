import unittest

from leaderboard import render, winner


class TestLeaderboard(unittest.TestCase):
    def test_nobody_played(self):
        self.assertEqual(render({}), "")
        self.assertIsNone(winner({}))

    def test_one_player(self):
        self.assertEqual(render({"ada": 30}), "1. ada 30")

    def test_winner(self):
        self.assertEqual(winner({"ada": 30, "bob": 10, "cy": 20}), "ada")

    def test_render_best_first(self):
        self.assertEqual(render({"ada": 30, "bob": 10, "cy": 20}),
                         "1. ada 30\n2. cy 20\n3. bob 10")


if __name__ == "__main__":
    unittest.main()
