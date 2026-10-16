import unittest

from people import Person, by_age, names


class TestByAge(unittest.TestCase):
    def test_youngest_first(self):
        roster = [Person("Ada", 36), Person("Linus", 21), Person("Grace", 45)]
        self.assertEqual(names(by_age(roster)), ["Linus", "Ada", "Grace"])


if __name__ == "__main__":
    unittest.main()
