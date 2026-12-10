"""Build ui-independent offline dictionary (dict.db) from WordNet (meanings) + CMUdict (pronunciation).
Run once before packaging:  python build_dict.py <nltk_data_dir>
"""
import os, sqlite3, sys

import nltk
nltk.data.path.insert(0, sys.argv[1])
from nltk.corpus import cmudict, wordnet as wn

ARPA = {"AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "EH": "e",
        "ER": "ɜr", "EY": "eɪ", "F": "f", "G": "ɡ", "HH": "h", "IH": "ɪ", "IY": "i", "JH": "dʒ", "K": "k", "L": "l", "M": "m",
        "N": "n", "NG": "ŋ", "OW": "oʊ", "OY": "ɔɪ", "P": "p", "R": "r", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "UH": "ʊ",
        "UW": "u", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
POS = {"n": "noun", "v": "verb", "a": "adjective", "s": "adjective", "r": "adverb"}


def ipa(phones):
    out = []
    for p in phones:
        base, stress = p.rstrip("012"), p[-1] if p[-1].isdigit() else ""
        sym = ARPA.get(base, base.lower())
        if base == "AH" and stress == "0":
            sym = "ə"
        if base == "ER" and stress == "0":
            sym = "ər"
        out.append(("ˈ" if stress == "1" else "ˌ" if stress == "2" else "") + sym)
    return "".join(out)


pron = cmudict.dict()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dict.db")
if os.path.exists(out):
    os.remove(out)
c = sqlite3.connect(out)
c.execute("CREATE TABLE d(key TEXT PRIMARY KEY, pos TEXT, def TEXT, ex TEXT, ipa TEXT)")
rows = {}
for lemma in wn.all_lemma_names():
    if "_" in lemma or not lemma.isascii():
        continue
    syns = wn.synsets(lemma)
    if not syns:
        continue
    # most frequent sense of this exact word (corpus counts), WordNet order breaks ties
    s = max(syns, key=lambda x: (sum(l.count() for l in x.lemmas() if l.name().lower() == lemma), -syns.index(x)))
    ex = next((e for x in syns[:3] for e in x.examples() if lemma in e.lower()), "")
    d = s.definition()
    rows[lemma] = (lemma, POS.get(s.pos(), ""), d[0].upper() + d[1:] + ".", ex, ipa(pron[lemma][0]) if lemma in pron else "")
for w, p in pron.items():                       # words with pronunciation only
    if w.isalpha() and w not in rows:
        rows[w] = (w, "", "", "", ipa(p[0]))
c.executemany("INSERT INTO d VALUES(?,?,?,?,?)", rows.values())
c.commit(); c.execute("VACUUM"); c.close()
print(len(rows), os.path.getsize(out) // 1024, "KB")
