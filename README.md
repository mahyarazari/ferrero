# Ferrero 🐐 — spelling trainer for IELTS Writing

A small Windows desktop app for practising English spelling by ear: a card hides the word (blurred), plays it with a local voice, and you type it.

- **My words** — read from your own Excel file (sheet `MyWords`, column A)
- **General · 2000** — 2000 B2–C2 IELTS words with tricky spelling (see `build_bank.py`)
- **Review** — the words *you* star ★. Remove them with one click when you're confident.

In My words and General, words you wrote wrong come first, then words you haven't seen. A word you write correctly leaves the list (star it to keep practising it in Review).
- Shows exactly which letters you missed, plus part of speech, pronunciation (IPA), a definition and an example
- Light (pistachio/cream) and dark (navy/violet) themes, female/male voice

## Privacy & security
Fully offline. The Ferrero wordmark uses the bundled Pacifico font (SIL Open Font License, see `ui/fonts/OFL.txt`). No network calls: the dictionary (WordNet + CMUdict) is bundled, speech uses only voices installed in Windows, and the page runs under a strict Content-Security-Policy. Progress is stored in SQLite at `%APPDATA%\Ferrero\spelling.db`; your Excel file is only read, never modified.

## Install
Download `Ferrero.exe` from Releases and run it. A small installer (Next → progress → Finish) copies it to `%LOCALAPPDATA%\Programs\Ferrero` and adds Desktop and Start-menu shortcuts. (The exe is unsigned, so SmartScreen may ask: *More info → Run anyway*.)

## Build from source
```
pip install pywebview openpyxl nltk pyinstaller
python -c "import nltk; [nltk.download(p, download_dir='nltk_data') for p in ('wordnet','cmudict')]"
python build_dict.py nltk_data
pyinstaller --onefile --windowed --name Ferrero --icon icon.ico --add-data "ui;ui" --add-data "dict.db;." main.py
```
