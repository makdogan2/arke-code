import unittest
from batching import chunks

class Hidden(unittest.TestCase):
    def test_even(self):
        self.assertEqual(chunks([1, 2, 3, 4], 2), [[1, 2], [3, 4]])

    def test_small_and_empty(self):
        self.assertEqual(chunks([1], 5), [[1]])
        self.assertEqual(chunks([], 3), [])

    def test_bad_size(self):
        with self.assertRaises(ValueError):
            chunks([1], 0)

    def test_strings(self):
        self.assertEqual(chunks("abcde", 3), ["abc", "de"])
