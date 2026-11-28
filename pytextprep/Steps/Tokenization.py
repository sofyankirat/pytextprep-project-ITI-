import re
from importlib import resources
from ..registry import register_step
from ..validation import requires_str
from ..exceptions import InvalidStepParamsError

@requires_str
def word_tokenize(text: str) -> list:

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
    Word_Token = re.compile(Letter + r"+(?:['-]" + Letter + "+)*")
    # Return every word in the text; anything else (spaces, punctuation like ، ؛ ؟) is skipped
    return Word_Token.findall(text)

@requires_str
def sent_tokenize(text: str) -> list:

    """
        Input: A string
        Process: Splits after ., ! or ? followed by a space and a capital letter or digit; does not split after common abbreviations (Dr., Mr., Mrs., e.g., i.e., etc.) or inside numbers like 3.14
        Output: List with the matched sentences
    """

    Sent_Token = re.compile(r"[.!?]+(?=\s+[A-Z0-9])")

    sentences = []
    start = 0
    
    Abbreviations = {"dr.", "mr.", "mrs.", "e.g.", "i.e.", "etc."} # set to speed the searching

    for i in Sent_Token.finditer(text):
        end = i.end()
        chunk = text[start:end]
        # lstrip removes any leading characters found in the given set
        # stopping at the first character that isn't in the set
        # solves this test case for instance 'He said "Dr. Ali" came. Then he left'
        last = (chunk.split())[-1].lstrip('"\'([{') 
        if last.lower() in Abbreviations:
            continue

        sentences.append(text[start:end].strip())
        start = end

    rest = text[start:].strip()
    if rest:
        sentences.append(rest)

    return sentences

def _load_stopwords(language: str = "en") -> set:

    """ Load the stopwords of the given language from resources/stopwords_<language>.txt as a set """

    # Only these languages have a stopwords file in resources/
    if language not in ("en", "ar"):
        raise InvalidStepParamsError(
            f"unsupported language {language!r}. Supported: ['en', 'ar']")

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
    if custom_words and extra_only == False:
        custom_words = {w.lower() for w in custom_words}
        words = words | set(custom_words)
    elif custom_words and extra_only == True:
        custom_words = {w.lower() for w in custom_words}
        words = set(custom_words)
    for i in message:
        if i.lower() not in words:
            ans.append(i)

    return " ".join(ans)

def _load_contractions():

    """ Load the contractions from contractions_en.tsv as a dictionary """
    path = resources.files("pytextprep").joinpath("resources", "contractions_en.tsv")
    text = path.read_text(encoding="utf-8")

    table = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        key, value = line.split(None, 1) # split on any whitespace (space or tabs) once
        table[key.strip().lower()] = value.strip()
    return table


@register_step("expand_contractions")
@requires_str
def expand_contractions(text: str) -> str:

    """
        Input: A string
        Process: Table-driven; handles ' and the curly ’; keeps the capital of the first letter
        Output: A string with contractions expanded
    """

    Punct = ".,!?;:\"()[]{}"
    message = text.replace("’", "'")
    table = _load_contractions()
    result = []

    for word in message.split():
        core = word.strip(Punct)
        key = core.lower()

        if key in table:
            extend = table[key]
            if core[0].isupper():
                extend = extend[0].upper() + extend[1:]
            word = word.replace(core, extend)

        result.append(word)

    return " ".join(result)