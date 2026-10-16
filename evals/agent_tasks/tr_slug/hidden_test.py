import unittest
from slug import slugify

class Hidden(unittest.TestCase):
    def test_reported(self):
        self.assertEqual(slugify("Çay Saati"), "cay-saati")
        self.assertEqual(slugify("ŞEKER"), "seker")

    def test_more_uppercase(self):
        self.assertEqual(slugify("Öğrenci Ünvanı"), "ogrenci-unvani")
        self.assertEqual(slugify("ĞÜŞÇÖ"), "gusco")

    def test_still_fine(self):
        self.assertEqual(slugify("  --Kış 2026!-- "), "kis-2026")
