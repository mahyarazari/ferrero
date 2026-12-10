<p align="center"><img src="docs/cover.jpg" alt="Ferrero – offline spelling trainer for IELTS Writing" width="820"></p>

# Ferrero 🐐🍨

**Hear it. Spell it. Remember it.** Ferrero is a small, fully offline Windows app for practising English spelling by ear, built for IELTS Writing preparation.

A card plays a word aloud while the word itself stays blurred. You type what you hear and press Enter. Ferrero then shows exactly which letters you missed, swapped or added, together with the word's pronunciation, part of speech, a plain definition and an example sentence.

> **Why "Ferrero"?** It's named after a delicious Ferrero ice cream from Gelato House, which inspired the name. The goat mascot is the app's logo.

## Features

| | |
|---|---|
| **My words** | Reads the words you keep in your own Excel file (sheet `MyWords`, column A) every time the app starts. |
| **General · 2000** | 2000 B2–C2 words that matter in IELTS Writing and are easy to misspell. |
| **Review** | Exactly the words you star ★. They stay until *you* click **Remove from review**. |
| **Letter-level feedback** | Missing letters (green), wrong letters (amber) and extra letters (struck through), computed by edit-distance alignment. |
| **Offline dictionary** | IPA pronunciation, part of speech, definition and example for ~160,000 words (WordNet + CMUdict), bundled with the app. |
| **Voices** | Female or male, using only the speech voices installed in Windows. |
| **Session memory** | Move back and forth with ← →. Answers are saved when the session ends, or on the next start if the app was closed mid-session. |
| **Themes** | Pistachio and cream light theme, navy and violet dark theme. Persian-keyboard warning. |

<p align="center"><img src="docs/feedback.jpg" width="49%"> <img src="docs/dark.jpg" width="49%"></p>

## How words are chosen

* **My words / General:** words you last wrote **wrong** come first (most mistakes first), then words you **haven't seen**. A word you write correctly leaves the list. Wrong words also come back once more at the end of the same session.
* **Review:** your starred words, ordered wrong first, then unseen, then the rest. Writing a word correctly never removes it; only you do.
* **The 2000-word list** ([`build_bank.py`](build_bank.py)) is built in two steps:
  * **Hand-picked words:** common IELTS errors (Cambridge Learner Corpus, IDP), confusable pairs, and Task 1 and Task 2 vocabulary.
  * **Automatically selected words:** they fill the list to 2000. They are chosen by:
    * how often they're used (B2–C2 band, via `wordfreq`)
    * how many spelling traps they contain: doubled letters, silent letters, *ie/ei*, *-ance/-ence*, *-able/-ible*, *-ous* and others
  * **Filters:** names, jargon and inflected forms are removed, and every word uses British spelling.

## Privacy & security

* **No network access at all.** The dictionary is bundled, and speech uses local Windows voices only (cloud "Natural" voices are excluded). The UI runs under a strict Content-Security-Policy.
* **Data stays on your PC.** Progress lives in SQLite at `%APPDATA%\Ferrero\spelling.db`, which also backs up your word list. Your Excel file is only read, never written.
* **Checks:** all SQL is parameterised, installer paths are passed through environment variables (never spliced into commands), and `bandit` reports no issues.

<p align="center"><img src="docs/lists-installer.jpg" width="820"></p>

## Install

1. Download **`Ferrero.exe`** from the [latest release](https://github.com/mahyarazari/ferrero/releases/latest).
2. Run it and click **Next**, then **Finish**. It installs for your user only (no admin rights needed) into `%LOCALAPPDATA%\Programs\Ferrero` and adds Desktop and Start-menu shortcuts.
3. On first launch, choose the Excel file that holds your words.

The exe is not code-signed, so Windows SmartScreen may ask you to confirm: *More info → Run anyway*.

## How it works

```
Ferrero.exe  (PyInstaller one-file bundle)
├─ Python runtime + main.py     backend: SQLite, Excel import, dictionary lookups, installer
├─ ui/index.html                the whole interface (HTML/CSS/JS), shown in a native window by pywebview (Edge WebView2)
├─ ui/installer.html            the Next → progress → Finish installer
└─ dict.db                      offline dictionary (WordNet + CMUdict)
```

When the exe starts, its contents are unpacked into a temporary folder and the bundled Python runs `main.py`. The backend opens a native window through **pywebview**, which uses Windows' built-in WebView2 engine to render the interface. JavaScript talks to Python through pywebview's JS API: reading words, saving answers and looking up definitions.

## Build from source

```bash
pip install pywebview openpyxl nltk wordfreq pyinstaller
python -c "import nltk; [nltk.download(p, download_dir='nltk_data') for p in ('wordnet','cmudict')]"
python build_bank.py nltk_data      # optional: regenerate the 2000-word list
python build_dict.py nltk_data      # offline dictionary -> dict.db
pyinstaller --onefile --windowed --name Ferrero --icon icon.ico --add-data "ui;ui" --add-data "dict.db;." main.py
```

Run `python main.py` to start it without building, or `python main.py --installer` to preview the installer.

## Credits

* [WordNet](https://wordnet.princeton.edu/) (Princeton) and [CMU Pronouncing Dictionary](http://www.speech.cs.cmu.edu/cgi-bin/cmudict) for definitions and pronunciation
* [wordfreq](https://github.com/rspeer/wordfreq) for word frequencies
* [Pacifico](https://fonts.google.com/specimen/Pacifico) font (SIL Open Font License, `ui/fonts/OFL.txt`)
* Built with [pywebview](https://pywebview.flowrl.com/), [openpyxl](https://openpyxl.readthedocs.io/) and [PyInstaller](https://pyinstaller.org/)
