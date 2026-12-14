package com.mahyarazari.ferrero

import android.webkit.JavascriptInterface
import org.json.JSONArray

/** The JavaScript API (same methods as the desktop pywebview API, minus the Excel ones). Strings in, JSON strings out. */
class Bridge(private val store: Store, private val tts: Speech, private val activity: MainActivity) {
    @JavascriptInterface fun state(): String = store.state().toString()
    @JavascriptInterface fun save_pending(json: String) = store.savePending(json)
    @JavascriptInterface fun commit(json: String): String { store.applyResults(JSONArray(json)); return state() }
    @JavascriptInterface fun bookmark(key: String, on: Boolean) = store.bookmark(key, on)
    @JavascriptInterface fun set_setting(k: String, v: String) { if (k in SETTINGS) store.setMeta(k, v.take(200)); if (k == "theme") activity.runOnUiThread { activity.applyBars(v == "dark") } }
    @JavascriptInterface fun define(word: String): String = store.define(word.take(64))?.toString() ?: "null"
    @JavascriptInterface fun export_progress() = activity.runOnUiThread { activity.exportProgress() }
    @JavascriptInterface fun voices(gender: String): String = tts.voices(gender).toString()
    @JavascriptInterface fun speak(word: String, rate: Double, voice: String) = tts.speak(word.take(64), rate.toFloat(), voice)

    companion object { val SETTINGS = setOf("theme", "voice", "count", "gender") }
}
