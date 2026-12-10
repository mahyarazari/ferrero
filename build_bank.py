"""Build the 2000-word General list (ui/ielts_words.js).

1. Hand-picked IELTS words first (Cambridge Learner Corpus errors, IDP lists, Task 1/Task 2 vocabulary),
   minus very common words whose spelling is not a challenge.
2. Filled up to 2000 with B2-C2 words chosen automatically:
   - real dictionary words (WordNet), not names
   - B2-C2 frequency band (wordfreq Zipf 2.9-4.8: not everyday, not obscure)
   - spelling traps: doubled letters, silent letters, ie/ei, -ance/-ence, -able/-ible, -ous, schwa vowels...
   ranked by how often they're used (more useful for writing) x how tricky they are to spell.
Run:  python build_bank.py <nltk_data_dir>
"""
import re, sys

import nltk
nltk.data.path.insert(0, sys.argv[1])
from nltk.corpus import wordnet as wn
from wordfreq import zipf_frequency

TARGET = 2000
zipf = lambda w: zipf_frequency(w, "en")

curated = open("ui/ielts_words.js", encoding="utf8").read().split("`")[1].split()
# keep the Cambridge corpus top errors even though they are common
KEEP = {"government", "environment", "different", "believe", "percentage", "society", "definitely", "necessary", "separate",
        "receive", "achieve", "beginning", "business", "argument", "whether", "although", "throughout", "foreign", "grateful",
        "accommodation", "address", "occurrence", "rhythm", "maintenance", "hierarchy", "entrepreneur", "nowadays", "until"}
EASY = {"their", "there", "which", "than", "then", "though", "through", "thought", "however", "increase", "decrease",
        "lose", "loose", "practice", "advice", "advise", "affect", "effect", "slightly", "usually", "similar", "develop"}
curated = [w for w in curated if w.lower() in KEEP or (w.lower() not in EASY and zipf(w) < 5.2)]

TRAPS = [r"([bcdfgklmnprstz])\1", r"ps|pn|rh|ght|ph|mn\b|sc[eiy]|^wr|^kn|gn|dge|tch", r"ie|ei", r"eau|ious|eous|uous|ous\b",
         r"ance\b|ence\b|ancy\b|ency\b|ant\b|ent\b", r"ible\b|able\b", r"ary\b|ery\b|ory\b", r"ise\b|ize\b|yse\b|cede\b|ceed\b",
         r"[^aeiou]y[^aeiou]", r"qu|x|chr|ch[^aeiou]|que\b", r"[aeiou]{3}", r"ae|oe"]


def difficulty(w):
    return sum(bool(re.search(p, w)) for p in TRAPS) + (len(w) >= 10) + (len(w) >= 13)


def is_real(w):
    syns = wn.synsets(w)
    return bool(syns) and not all(s.instance_hypernyms() for s in syns) and any(
        l.name() == w for s in syns for l in s.lemmas())


NO_ISE = {"seize", "size", "prize", "capsize", "baptize", "downsize", "oversize"}


def british(w):
    """IELTS accepts both, but one spelling system is used throughout: prefer the British form."""
    if w not in NO_ISE:
        for us, uk in (("ization", "isation"), ("izing", "ising"), ("ized", "ised"), ("izer", "iser"), ("izable", "isable"), ("ize", "ise"), ("yze", "yse")):
            if us in w and (len(us) > 3 or w.endswith((us, us + "s"))):
                return w.replace(us, uk)
    for us, uk in (("eling", "elling"), ("eled", "elled"), ("ior", "iour"), ("hor", "hour"), ("vor", "vour"), ("bor", "bour"),
                   ("lor", "lour"), ("mor", "mour"), ("ter", "tre"), ("ense", "ence"), ("og", "ogue")):
        if us in w:
            v = w.replace(us, uk)
            if zipf(v) >= 2.5:
                return v
    return w


seen = {w.lower() for w in curated}
cands = []
for w in set(wn.all_lemma_names()):
    if w in seen or not w.isalpha() or not w.isascii() or len(w) < 6:
        continue
    f = zipf(w)
    if not 2.9 <= f <= 4.8:
        continue
    d = difficulty(w)
    if d < 2 or not is_real(w):
        continue
    if w.endswith("s") and wn.morphy(w[:-1]):   # plural of another word
        continue
    base = wn.morphy(w, wn.VERB)
    if w.endswith(("ing", "ed")) and base and base != w:   # inflected verb form
        continue
    # specialist jargon: every sense belongs to a technical field (medicine, chemistry...) and the word is rare
    if f < 3.6 and all(s.topic_domains() for s in wn.synsets(w)):
        continue
    if re.search(r"sex|porn|rape|nazi|drug|kill|suicid|murder", w):
        continue
    w = british(w)
    if w in seen:
        continue
    seen.add(w)
    cands.append((f * 1.3 + min(d, 4), w))
cands.sort(reverse=True)
bank = curated + [w for _, w in cands][: TARGET - len(curated)]
lines = [" ".join(bank[i:i + 15]) for i in range(0, len(bank), 15)]
open("ui/ielts_words.js", "w", encoding="utf8").write(
    "// 2000 IELTS Writing words, B2-C2, chosen for tricky spelling. Order = priority (see build_bank.py).\n"
    "window.IELTS_BANK = `\n" + "\n".join(lines) + "\n`.trim().split(/\\s+/);\n")
print(len(curated), "curated +", len(bank) - len(curated), "selected =", len(bank))
print("sample:", [w for _, w in cands][:40])
print("tail:", [w for _, w in cands][TARGET - len(curated) - 30: TARGET - len(curated)])
