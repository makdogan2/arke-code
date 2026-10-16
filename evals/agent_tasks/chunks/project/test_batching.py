import unittest

from batching import chunks


class TestChunks(unittest.TestCase):
    def test_uneven(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])


if __name__ == "__main__":
    unittest.main()
