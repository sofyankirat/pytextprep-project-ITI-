from importlib import resources
import re
from ..registry import register_step
from ..validation import requires_str
from ..exceptions import InvalidStepParamsError

# ---------------------------------------------------------------
#   Support Arabic Text with Arabic Text Preprocessing, Normalization and Removing Stopwords
#   1. normalize_arabic          (clean Arabic spelling variants)
#   2. Arabic-aware word_tokenize (Remove punctuation)
#   3. Arabic stopword list      (loaded by _load_stopwords)
#   4. remove_stopwords with language="en" / "ar"
# ---------------------------------------------------------------

# normalize_arabic = register_step("normalize_arabic")(requires_str(normalize_arabic))
@register_step("normalize_arabic")
@requires_str
def normalize_arabic(text: str, taa_marbuta: bool = False) -> str:

    """
        Input: A string and an optional boolean taa_marbuta
        Process: Removes tashkeel (diacritics), superscript alef and tatweel; unifies alef forms (أ إ آ -> ا) and alef maksura (ى -> ي); optionally turns taa marbuta (ة) into haa (ه)
        Output: The normalized string
    """

    # Characters to delete: tashkeel (U+064B-U+0652), superscript alef (U+0670), tatweel (U+0640)
    Remove = re.compile("[\u064B-\u0652\u0670\u0640]")
    # Characters to replace one-to-one
    Map = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"})
    text = Remove.sub("", text)
    text = text.translate(Map)
    if taa_marbuta:
        text = text.replace("ة", "ه")
    return text

@register_step("word_tokenize")
@requires_str
def word_tokenize(text: str, as_string: bool=False):

    """
        Input: A string
        Process: Splits into words; keeps internal apostrophes and hyphens; drops punctuation
        Output: List with the matched words
    """

    # A "letter" is a normal letter or digit (but not "_"), or an Arabic diacritic (tashkeel)
    # Without the diacritics part, a vowelled word like مَدْرَسَةٌ would be split at every mark
    Letter = r"(?:[^\W_]|[\u064b-\u0652])"
    # Pattern shape: Letter+  (?: ['-] Letter+ )*
    # Meaning: letters, then optionally (an apostrophe or hyphen + more letters), repeated
    # Matches: hello, don't, state-of-the-art, مَدْرَسَةٌ
    # قال عبد-الرحمن: مرحبًا! -> قال عبد-الرحمن مرحبًا
    Word_Token = re.compile(Letter + r"+(?:['-]" + Letter + "+)*") 
    # Return every word in the text; anything else (spaces, punctuation like ، ؛ ؟) is skipped
    words = Word_Token.findall(text)
    if as_string:
        return " ".join(words)
    return words


def _load_stopwords(language: str = "en") -> set:

    """ Load the stopwords of the given language from resources/stopwords_<language>.txt as a set """

    # Only these languages have a stopwords file in resources/
    if language not in ("en", "ar"):
        raise InvalidStepParamsError(
            f"unsupported language {language!r}. Supported: ['en', 'ar']")

    # files("pytextprep") = the folder where the package is installed
    # joinpath adds the rest, so for language="ar" the final path is:
    # <where pytextprep is installed>/pytextprep/resources/stopwords_ar.txt
    # Why not open("resources/stopwords_ar.txt")?
    # A relative path is searched from the folder where the program is run, so it breaks
    # when we run from another folder or after pip install. files() starts from the package itself
    path = resources.files("pytextprep").joinpath("resources", f"stopwords_{language}.txt")
    text = path.read_text(encoding="utf-8")

    words = set()
    for w in text.splitlines():
        w = w.strip()
        if w:
            words.add(w.lower())

    return words


@register_step("remove_stopwords")
@requires_str
def remove_stopwords(text: str, custom_words: list=None, extra_only: bool=False, language: str="en") -> str:

    """
        Input: A string, an optional list of custom words, a boolean extra_only, and a language code ("en" or "ar")
        Process: Case-insensitive. Uses the built-in stopword list of the chosen language plus custom_words; extra_only=True uses only the custom list. Keeps negations (not, no, nor in English; لا, لم, لن, ليس, ما in Arabic) because they flip meaning
        Output: A string without the stopwords
    """

    message = text.split()
    ans = []
    words = set()
    if extra_only == False:
        words = _load_stopwords(language)
    if custom_words  and extra_only == False:
        custom_words = {w.lower() for w in custom_words}
        words = words | set(custom_words)
    elif custom_words  and extra_only == True:
        words = {w.lower() for w in custom_words}
    for i in message:
        if i.lower() not in words:
            ans.append(i)

    return " ".join(ans)