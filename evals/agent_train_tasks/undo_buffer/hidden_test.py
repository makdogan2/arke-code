import unittest
from editor import TextBuffer

class Hidden(unittest.TestCase):
    def test_undo_two_deletes(self):
        buffer = TextBuffer("abcdef")
        buffer.delete(0, 2)
        buffer.delete(0, 2)
        self.assertEqual(buffer.text, "ef")
        self.assertTrue(buffer.undo())
        self.assertEqual(buffer.text, "cdef")
        self.assertTrue(buffer.undo())
        self.assertEqual(buffer.text, "abcdef")
        self.assertFalse(buffer.undo())

    def test_mixed_edits_unwind_in_order(self):
        buffer = TextBuffer("one two")
        buffer.insert(3, " and")
        buffer.delete(0, 4)
        buffer.insert(0, "> ")
        self.assertEqual(buffer.text, "> and two")
        states = []
        while buffer.undo():
            states.append(buffer.text)
        self.assertEqual(states, ["and two", "one and two", "one two"])

    def test_edit_after_undo(self):
        buffer = TextBuffer("abc")
        buffer.delete(1, 2)
        buffer.undo()
        buffer.insert(3, "d")
        self.assertEqual(buffer.text, "abcd")
        buffer.undo()
        self.assertEqual(buffer.text, "abc")
