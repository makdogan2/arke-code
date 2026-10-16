import unittest
from tags import add_tag

class Hidden(unittest.TestCase):
    def test_existing_list_is_extended(self):
        tags = ["go"]
        self.assertIs(add_tag("Zig", tags), tags)
        self.assertEqual(tags, ["go", "zig"])

    def test_no_duplicates(self):
        self.assertEqual(add_tag(" GO ", ["go"]), ["go"])

    def test_many_calls_stay_clean(self):
        for name in ["a", "b", "c"]:
            self.assertEqual(add_tag(name), [name])
