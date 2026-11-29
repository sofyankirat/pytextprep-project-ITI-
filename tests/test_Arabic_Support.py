import unittest

from pytextprep import Pipeline
from pytextprep.exceptions import InvalidStepParamsError
from pytextprep.Steps.Arabic_Support_Feature import (
    normalize_arabic, word_tokenize, remove_stopwords,
)


# Each class that inherits from unittest.TestCase is a group of tests
# TestCase gives us ready tools like assertEqual and assertRaises, used with self.
# unittest finds these classes automatically and runs every method whose name starts with "test"
# The class name is free, but it usually starts with "Test" + what it tests
# We split tests into classes to group similar ones (normalize_arabic tests in one class, word_tokenize in another)

class TestNormalizeArabic(unittest.TestCase):

    def test_remove_tashkeel(self):
        self.assertEqual(normalize_arabic("مُحَمَّدٌ"), "محمد")

    def test_alef_variants(self):
        self.assertEqual(normalize_arabic("أحمد"), "احمد")
        self.assertEqual(normalize_arabic("إسلام"), "اسلام")
        self.assertEqual(normalize_arabic("آمن"), "امن")

    def test_remove_tatweel(self):
        self.assertEqual(normalize_arabic("كبيـــــر"), "كبير")

    def test_alef_maksura_to_yaa(self):
        self.assertEqual(normalize_arabic("على"), "علي")

    def test_taa_marbuta_default_unchanged(self):
        self.assertEqual(normalize_arabic("مدرسة"), "مدرسة")

    def test_taa_marbuta_true(self):
        self.assertEqual(normalize_arabic("مدرسة", taa_marbuta=True), "مدرسه")

    def test_mixed_text(self):
        self.assertEqual(normalize_arabic("Hi أَحْمَد"), "Hi احمد")

    def test_idempotent(self):
        once = normalize_arabic("مُحَمَّدٌ كبيـــر")
        self.assertEqual(normalize_arabic(once), once)

    def test_empty_string(self):
        self.assertEqual(normalize_arabic(""), "")

    def test_wrong_type(self):
        for value, type_name in ((None, "NoneType"), (42, "int")):
            with self.subTest(value=value):
                with self.assertRaisesRegex(TypeError, type_name):
                    normalize_arabic(value)


class TestNormalizeArabicInPipeline(unittest.TestCase):

    def test_works_as_a_step(self):
        p = Pipeline([("normalize_arabic", {})])
        self.assertEqual(p.transform("أَحْمَد"), "احمد")

    def test_step_with_param(self):
        p = Pipeline([("normalize_arabic", {"taa_marbuta": True})])
        self.assertEqual(p.transform("مدرسة"), "مدرسه")



class TestArabicWordTokenize(unittest.TestCase):

    def test_arabic_marks_dropped(self):
        # ، ؛ ؟ are punctuation, so they are skipped
        self.assertEqual(
            word_tokenize("هل ذهبت؟ نعم، ذهبت؛"),
            ["هل", "ذهبت", "نعم", "ذهبت"],
        )

    def test_empty_input(self):
        self.assertEqual(word_tokenize(""), [])

    def test_wrong_type(self):
        with self.assertRaisesRegex(TypeError, "int"):
            word_tokenize(42)


class TestArabicStopwords(unittest.TestCase):

    def test_arabic_stopwords(self):
        self.assertEqual(
            remove_stopwords("ذهب الولد في الصباح", language="ar"),
            "ذهب الولد الصباح",
        )

    def test_arabic_negation_kept(self):
        # negations flip the meaning, so they are not removed
        self.assertEqual(
            remove_stopwords("لا احب الدرس", language="ar"),
            "لا احب الدرس",
        )

    def test_unsupported_language(self):
        with self.assertRaises(InvalidStepParamsError) as ctx:
            remove_stopwords("hello", language="fr")
        self.assertEqual(
            str(ctx.exception),
            "unsupported language 'fr'. Supported: ['en', 'ar']",
        )


if __name__ == "__main__":
    unittest.main()