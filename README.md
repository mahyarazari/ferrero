# Ferrero 🐐 — spelling trainer for IELTS Writing

A small Windows desktop app for practising English spelling by ear: a card hides the word (blurred), plays it with a local voice, and you type it.

- **My words** — read from your own Excel file (sheet `MyWords`, column A)
- **General · 1000** — 1000 intermediate–advanced IELTS words that are often misspelled
- **Review** — words you've practised or bookmarked: 60% yours / 40% general, highest priority first
- Shows exactly which letters you missed, plus part of speech, pronunciation (IPA), a definition and an example
- Importance score per word: rises with mistakes, falls with every correct answer, drops sharply once mastered (3 in a row); ⭐ bookmarks add a fading bonus
- Light (pistachio/cream) and dark (navy/violet) themes, female/male voice

## Privacy & security
Fully offline. No network calls: the dictionary (WordNet + CMUdict) is bundled, speech uses only voices installed in Windows, and the page runs under a strict Content-Security-Policy. Progress is stored in SQLite at `%APPDATA%\Ferrero\spelling.db`; your Excel file is only read, never modified.

## Install
Download `Ferrero.exe` from Releases and run it. A small installer (Next → progress → Finish) copies it to `%LOCALAPPDATA%\Programs\Ferrero` and adds Desktop and Start-menu shortcuts. (The exe is unsigned, so SmartScreen may ask: *More info → Run anyway*.)

## Build from source
```
pip install pywebview openpyxl nltk pyinstaller
python -c "import nltk; [nltk.download(p, download_dir='nltk_data') for p in ('wordnet','cmudict')]"
python build_dict.py nltk_data
pyinstaller --onefile --windowed --name Ferrero --icon icon.ico --add-data "ui;ui" --add-data "dict.db;." main.py
```
