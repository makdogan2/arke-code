"""A tiny text buffer with undo, the heart of a text editor."""


class TextBuffer:
    def __init__(self, text=""):
        self.text = text
        self._history = []

    def insert(self, position, new_text):
        """Put new_text in front of the character at `position`."""
        self._history.append(self.text)
        self.text = self.text[:position] + new_text + self.text[position:]

    def delete(self, start, end):
        """Remove the characters from `start` up to, but not including, `end`."""
        self.text = self.text[:start] + self.text[end:]
        self._history.append(self.text)

    def undo(self):
        """Take back the last insert or delete. Returns False when there is nothing
        left to take back."""
        if not self._history:
            return False
        self.text = self._history.pop()
        return True
