# pytextprep

A small, dependency-free text preprocessing library for NLP. It has cleaning functions, tokenizers, a Porter stemmer, a rule-based lemmatizer, **Arabic support**, and a `Pipeline` that runs steps by name.

Python standard library only. No third-party packages.

## Features

- **Pipeline**: chain steps by name. Mistakes are reported when the pipeline is built, not when it runs.
- **Cleaning**: lowercase, whitespace, URLs, emails, punctuation, HTML, mentions, hashtags, digits and emojis.
- **Tokenization**: word and sentence tokenizers, stopword removal and contraction expansion.
- **Stemming and lemmatizing**: the original 1980 Porter stemmer and a rule-based lemmatizer.
- **Arabic support**: normalization, Arabic-aware punctuation handling and tokenization, and an Arabic stopword list. See [Arabic support](#arabic-support).
- **Extensible**: add a new step with one decorator.

## Quick start

```python
from pytextprep import Pipeline

pipe = Pipeline([
    ("lowercase", {}),
    ("remove_urls", {}),
    ("remove_punctuation", {"keep_emojis": False}),
    ("remove_stopwords", {}),
    ("stem", {}),
])

print(pipe)
print(pipe.transform("Running to see www.iti.gov.eg/courses, NOW!"))
print(pipe.transform("Cats are running", return_tokens=True))
print(pipe.transform_batch(["Cats running", "Dogs barking"]))
```

Every step takes a `str` and returns a `str`. Steps that need words split the text inside and rejoin it with single spaces.

## Arabic support

Arabic text needs its own handling. Diacritics and tatweel change how a word is written but not what it means. Arabic punctuation uses different characters. And the stopword list is in another language.

This feature adds three pieces that work together in one `Pipeline`:

| Step | What it does |
| --- | --- |
| `normalize_arabic` | Removes diacritics (tashkeel) and tatweel. Unifies the alef forms أ إ آ into ا and ى into ي. Optional: `taa_marbuta=True` turns ة into ه. |
| `remove_punctuation` and `word_tokenize` | Treat the Arabic comma ، semicolon ؛ and question mark ؟ as punctuation, not as letters. |
| `remove_stopwords(language="ar")` | Removes words from a list of 223 Arabic stopwords in `pytextprep/resources/stopwords_ar.txt`. Negations (لا لم لن ليس ما) stay, because they flip the meaning. |

### Example

```python
from pytextprep import Pipeline

p = Pipeline([
    ("normalize_arabic", None),
    ("remove_punctuation", None),
    ("remove_stopwords", {"language": "ar"}),
])

print(p.transform("الطالبُ يَقرَأُ، في المَكتَبةِ!"))
# الطالب يقرا المكتبة
```

### What each step changes

**1. `normalize_arabic`**

| Rule | Before | After |
| --- | --- | --- |
| Remove diacritics | مَدْرَسَةٌ | مدرسة |
| Remove tatweel | كِتَـــاب | كتاب |
| Unify alef | أحمد، إبراهيم، آمنة | احمد، ابراهيم، امنة |
| Taa marbuta (`taa_marbuta=True`) | مدرسة | مدرسه |

**2. `remove_punctuation`**

| Rule | Before | After |
| --- | --- | --- |
| Quotes and brackets | قرأت «الكتاب» (اليوم) | قرأت الكتاب اليوم |
| Emoji kept (default) | رائع 😍! | رائع 😍 |
| Emoji removed (`keep_emojis=False`) | رائع 😍! | رائع |

**3. `remove_stopwords(language="ar")`**

| Rule | Before | After |
| --- | --- | --- |
| Removes a stopword | ذهب الولد في الصباح | ذهب الولد الصباح |
| Removes every match | هذا الكتاب هو الافضل | الكتاب الافضل |
| Both spellings of a word | إذا حضر الولد | حضر الولد |
| Keeps negations | لا احب الدرس | لا احب الدرس |

### Design notes

- **Run `normalize_arabic` first.** Stopword matching is exact, word by word. A word that still has diacritics will not match the list.
- **Negations are kept.** Removing لا or لم would change the meaning of a sentence. The English list does the same with `not`, `no` and `nor`.
- **The list is a plain text file.** It lives in `pytextprep/resources/`, next to the English list, so it is easy to read and extend.

### Arabic tests and demo

- `tests/test_normalize_arabic.py` tests the normalization rules.
- `demo_arabic.ipynb` runs the Arabic pipeline on real sentences, together with its tests.

## Errors

Mistakes are reported when the pipeline is built, not when it runs.

```python
Pipeline([("remove_url", {})])
# UnknownStepError: 'remove_url' is not a step. Did you mean 'remove_urls'?

Pipeline([("remove_punctuation", {"keep_emoji": False})])
# InvalidStepParamsError: 'remove_punctuation' got an unexpected parameter 'keep_emoji'. ...
```

## API reference

### Cleaning (`pytextprep/Steps/Cleaning.py`)

| Function | Description | Tested in |
| --- | --- | --- |
| `lowercase(text)` | Lowercase with `str.casefold()` | `tests/test_cleaning.py` |
| `normalize_whitespace(text)` | Tabs, newlines and repeated spaces become one space; ends stripped | `tests/test_cleaning.py` |
| `remove_urls(text, replace_with="")` | Removes `http://`, `https://` and `www.` links; trailing punctuation stays | `tests/test_cleaning.py` |
| `remove_emails(text, replace_with="")` | Removes `name@domain.tld` addresses | `tests/test_cleaning.py` |
| `remove_punctuation(text, keep_emojis=True)` | Deletes apostrophes; other punctuation becomes a space. Handles the Arabic marks ، ؛ ؟ and « » | `tests/test_cleaning.py` |
| `normalize_repeating_chars(text, keep=1)` | Cuts a letter repeated 3+ times to `keep` copies; doubles stay | `tests/test_cleaning.py` |
| `remove_html(text)` | Removes tags, then decodes entities | `tests/test_cleaning.py` |
| `remove_mentions(text)` | Removes `@user` handles, but not emails | `tests/test_cleaning.py` |
| `remove_hashtags(text, keep_word=False)` | Removes hashtags; `keep_word=True` keeps the word | `tests/test_cleaning.py` |
| `remove_digits(text)` | Removes all digits | `tests/test_cleaning.py` |
| `handle_emojis(text, mode="remove")` | `"remove"` deletes emojis; `"text"` replaces them with `:unicode_name:` | `tests/test_cleaning.py` |

### Normalization (`pytextprep/Steps/normalize_arabic.py`, `pytextprep/Steps/remove_accents.py`)

| Function | Description | Tested in |
| --- | --- | --- |
| `normalize_arabic(text, taa_marbuta=False)` | Removes diacritics and tatweel; unifies alef forms and ى; `taa_marbuta=True` turns ة into ه | `tests/test_normalize_arabic.py` |
| `remove_accents(text)` | Removes accent marks from letters | `tests/test_remove_accents.py` |

### Tokenization and filtering (`pytextprep/Steps/Tokenization.py`)

| Function | Description | Tested in |
| --- | --- | --- |
| `word_tokenize(text)` | Splits into words; keeps internal apostrophes and hyphens; Arabic punctuation is not part of a word | `tests/test_tokenization.py` |
| `sent_tokenize(text)` | Splits into sentences; skips abbreviations and numbers like `3.14` | `tests/test_tokenization.py` |
| `remove_stopwords(text, custom_words=None, extra_only=False, language="en")` | Case-insensitive stopword removal; keeps `not`, `no`, `nor`. `language="ar"` uses the Arabic list and keeps the Arabic negations | `tests/test_tokenization.py` |
| `expand_contractions(text)` | Table-driven; handles `'` and `’`; keeps the first capital | `tests/test_tokenization.py` |

`word_tokenize` and `sent_tokenize` return lists, so they are not pipeline steps. Call them directly.

### Stemming and lemmatizing

| Function | Description | Tested in |
| --- | --- | --- |
| `stem(text)` | Porter stemmer (original 1980 algorithm, steps 1a to 5b) | `tests/test_stemming.py` |
| `lemmatize(text)` | Rule-based: irregular forms first, then plural rules | `tests/test_lemmatization.py` |

### Pipeline (`pytextprep/pipeline.py`)

| Function | Description | Tested in |
| --- | --- | --- |
| `Pipeline(steps)` | Builds a pipeline from `(step_name, params)` pairs | `tests/test_pipeline.py` |
| `Pipeline.transform(text, return_tokens=False)` | Runs all steps in order on one text | `tests/test_pipeline.py` |
| `Pipeline.transform_batch(texts)` | Runs `transform` on a list of texts | `tests/test_pipeline.py` |
| `Pipeline.steps` | Returns the configured steps | `tests/test_pipeline.py` |

### Registry and exceptions

| Name | Description | Tested in |
| --- | --- | --- |
| `register_step(name)` | Decorator that registers a function as a step | `tests/test_pipeline.py` |
| `get_step(name)` | Returns a registered step or raises `UnknownStepError` | `tests/test_pipeline.py` |
| `available_steps()` | Returns the registered step names, sorted | `tests/test_pipeline.py` |
| `PyTextPrepError` | Base class of all package errors | `tests/test_pipeline.py` |
| `UnknownStepError` | Unknown step name, with a "did you mean" suggestion | `tests/test_pipeline.py` |
| `InvalidStepParamsError` | A step got a parameter it does not accept | `tests/test_pipeline.py` |

## Project layout

```
pytextprep/
├── pytextprep/
│   ├── __init__.py
│   ├── exceptions.py
│   ├── pipeline.py
│   ├── registry.py
│   ├── validation.py
│   ├── resources/
│   │   ├── contractions_en.tsv
│   │   ├── stopwords_ar.txt
│   │   └── stopwords_en.txt
│   └── Steps/
│       ├── Cleaning.py
│       ├── lemmatization.py
│       ├── normalize_arabic.py
│       ├── Porter_Stemmer.py
│       ├── remove_accents.py
│       └── Tokenization.py
├── tests/
├── demo_arabic.ipynb
├── LICENSE
└── README.md
```

## Adding a new step

```python
from pytextprep.registry import register_step
from pytextprep.validation import requires_str

@register_step("uppercase")
@requires_str
def uppercase(text: str) -> str:
    return text.upper()
```

The `Pipeline` class does not need any change.

## Running the tests

```
python -m unittest discover -s tests -v
```

## License

MIT. See the [LICENSE](LICENSE) file for the full text.
