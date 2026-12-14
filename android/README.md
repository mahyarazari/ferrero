# Ferrero for Android 🐐🍨

Android version of [Ferrero](https://github.com/mahyarazari/ferrero): hear a word, type it, see exactly which letters you missed.
Same UI, same word-selection logic and same data model as the desktop app, with two tabs: **General · 2000** and **Review**. There is no "My words" tab.

## Architecture (same as desktop)

```
Ferrero.apk
├─ MainActivity.kt   native window: a locked-down WebView (desktop: pywebview)
├─ Bridge.kt         JS API: state · commit · save_pending · bookmark · set_setting · define · export
├─ Store.kt          SQLite: words / meta / pending tables + offline dictionary lookups (desktop: main.py)
├─ Speech.kt         Android text-to-speech, on-device voices only
└─ assets/
   ├─ ui/index.html  the whole interface (desktop index.html, adapted for touch)
   ├─ ui/ielts_words.js   the 2000-word list
   └─ dict.db        offline dictionary (WordNet + CMUdict), built by tools/build_dict.py
```

## Security & privacy

* **No permissions at all.** No `INTERNET`, no storage, no microphone. The app cannot reach the network.
* WebView serves files only from inside the APK (`WebViewAssetLoader`). Every other request returns 403 and any navigation away is blocked. File and content access are off, there is no mixed content, and a strict CSP sets `connect-src 'none'`.
* Speech uses only voices installed on the phone. Network voices are filtered out.
* Data lives in the app's private folder (`spelling.db`). Backup and device transfer are disabled, so nothing goes to the cloud.
* All SQL is parameterised. Input lengths and setting keys are capped and whitelisted in the bridge.
* Export progress uses the system file picker (CSV). No storage permission is needed.

## Build

Requires JDK 17 or 21, plus the Android SDK (platform 35 and build-tools), for example from Android Studio.

```bash
# 1) offline dictionary (optional: without it the app works but shows no definitions)
pip install nltk
python -c "import nltk; [nltk.download(p, download_dir='nltk_data') for p in ('wordnet','cmudict')]"
python tools/build_dict.py nltk_data && move tools\dict.db app\src\main\assets\dict.db

# 2) APK
gradle wrapper        # once, or open the folder in Android Studio
./gradlew assembleRelease     # -> app/build/outputs/apk/release/app-release.apk
```

The release build is signed with the debug key so it installs right away. Use your own key before sharing it.
