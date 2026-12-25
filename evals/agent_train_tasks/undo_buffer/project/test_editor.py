import unittest

from editor import TextBuffer


class TestTextBuffer(unittest.TestCase):
    def test_insert(self):
        buffer = TextBuffer("hello")
        buffer.insert(5, " world")
        self.assertEqual(buffer.text, "hello world")

    def test_delete(self):
        buffer = TextBuffer("hello world")
        buffer.delete(5, 11)
        self.assertEqual(buffer.text, "hello")

    def test_undo_insert(self):
        buffer = TextBuffer("hello")
        buffer.insert(0, "oh, ")
        self.assertTrue(buffer.undo())
        self.assertEqual(buffer.text, "hello")

    def test_nothing_to_undo(self):
        self.assertFalse(TextBuffer("hello").undo())

    def test_undo_delete(self):
        buffer = TextBuffer("hello world")
        buffer.delete(5, 11)
        self.assertTrue(buffer.undo())
        self.assertEqual(buffer.text, "hello world")


if __name__ == "__main__":
    unittest.main()
