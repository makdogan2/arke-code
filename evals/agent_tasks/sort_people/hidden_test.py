import unittest
from people import Person, by_age, names

class Hidden(unittest.TestCase):
    def test_ties_alphabetical(self):
        roster = [Person("Zoe", 30), Person("Bob", 30), Person("Amy", 31)]
        self.assertEqual(names(by_age(roster)), ["Bob", "Zoe", "Amy"])

    def test_input_not_changed(self):
        roster = [Person("B", 2), Person("A", 1)]
        by_age(roster)
        self.assertEqual(names(roster), ["B", "A"])
