package com.mahyarazari.ferrero

import android.content.Context
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

/**
 * Text-to-speech using only voices installed on the phone: network voices are filtered out
 * and network synthesis is never requested, so the word never leaves the device.
 */
class Speech(ctx: Context, onReady: () -> Unit) {
    @Volatile private var ready = false
    private val tts: TextToSpeech = TextToSpeech(ctx.applicationContext) { status ->
        ready = status == TextToSpeech.SUCCESS
        if (ready) tts.language = Locale.UK
        onReady()
    }

    private val female = Regex("female|-x-(gba|gbc|sfg|tpc|tpf|iob|iog)|zira|hazel|susan|libby|sonia|emma|ava|jenny", RegexOption.IGNORE_CASE)
    private val male = Regex("(^|[^e])male|-x-(gbb|gbd|gbg|rjs|tpd|iom|iol)|david|george|ryan|guy|brian", RegexOption.IGNORE_CASE)
    private fun genderOf(v: Voice) = when { female.containsMatchIn(v.name) -> "female"; male.containsMatchIn(v.name) -> "male"; else -> "any" }

    private fun local(): List<Voice> = if (!ready) emptyList() else try {
        tts.voices.orEmpty().filter {
            it.locale.language == "en" && !it.isNetworkConnectionRequired &&
                !it.features.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)
        }.sortedWith(compareBy({ it.locale.country != "GB" }, { it.name }))
    } catch (e: Exception) { emptyList() }

    fun voices(gender: String): JSONArray {
        val all = local()
        val pick = all.filter { genderOf(it) == gender || genderOf(it) == "any" }.ifEmpty { all }
        return JSONArray(pick.map { JSONObject().put("name", it.name).put("lang", it.locale.country) })
    }

    fun speak(word: String, rate: Float, voiceName: String) {
        if (!ready || word.isBlank()) return
        val v = local().firstOrNull { it.name == voiceName } ?: local().firstOrNull()
        if (v != null) tts.voice = v
        tts.setSpeechRate(rate / 0.9f)   // the UI's 0.9 = normal speed
        tts.speak(word, TextToSpeech.QUEUE_FLUSH, android.os.Bundle(), "w")
    }

    fun shutdown() = tts.shutdown()
}
