package com.mahyarazari.ferrero

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.LocalDate

/**
 * Same data model as the desktop app (main.py), stored in the app's private folder:
 *   words   - the 2000 IELTS words with their practice history
 *   meta    - settings (theme, voice, gender, session size)
 *   pending - answers of an unfinished session (applied on next start if the app was closed)
 * All SQL is parameterised.
 */
class Store(private val ctx: Context) : SQLiteOpenHelper(ctx, "spelling.db", null, 1) {

    val bank: List<String> by lazy {
        ctx.assets.open("ui/ielts_words.js").bufferedReader().use { it.readText() }
            .split("`")[1].split(Regex("\\s+")).filter { it.isNotBlank() }
    }

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("CREATE TABLE IF NOT EXISTS words(key TEXT PRIMARY KEY, word TEXT, src TEXT, correct INT DEFAULT 0, wrong INT DEFAULT 0, " +
                "streak INT DEFAULT 0, bookmark INT DEFAULT 0, bm_correct INT DEFAULT 0, last TEXT DEFAULT '')")
        db.execSQL("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT)")
        db.execSQL("CREATE TABLE IF NOT EXISTS pending(id INT PRIMARY KEY, json TEXT)")
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {}

    fun init() {
        val db = writableDatabase
        db.beginTransaction()
        try {
            val st = db.compileStatement("INSERT OR IGNORE INTO words(key,word,src) VALUES(?,?,'ielts')")
            for (w in bank) { st.bindString(1, w.lowercase()); st.bindString(2, w); st.executeInsert(); st.clearBindings() }
            db.setTransactionSuccessful()
        } finally { db.endTransaction() }
        // finish a session that was interrupted by closing the app
        db.rawQuery("SELECT json FROM pending WHERE id=1", null).use { if (it.moveToFirst()) applyResults(JSONArray(it.getString(0))) }
    }

    fun getMeta(k: String): String? =
        readableDatabase.rawQuery("SELECT v FROM meta WHERE k=?", arrayOf(k)).use { if (it.moveToFirst()) it.getString(0) else null }

    fun setMeta(k: String, v: String) {
        writableDatabase.insertWithOnConflict("meta", null, ContentValues().apply { put("k", k); put("v", v) }, SQLiteDatabase.CONFLICT_REPLACE)
    }

    fun state(): JSONObject {
        val words = JSONArray()
        readableDatabase.rawQuery("SELECT key,word,src,correct,wrong,streak,bookmark,bm_correct,last FROM words WHERE src='ielts'", null).use { c ->
            while (c.moveToNext()) words.put(JSONObject().apply {
                put("key", c.getString(0)); put("word", c.getString(1)); put("src", c.getString(2))
                put("correct", c.getInt(3)); put("wrong", c.getInt(4)); put("streak", c.getInt(5))
                put("bookmark", c.getInt(6)); put("bm_correct", c.getInt(7)); put("last", c.getString(8))
            })
        }
        val settings = JSONObject()
        for (k in listOf("theme", "voice", "count", "gender")) settings.put(k, getMeta(k) ?: JSONObject.NULL)
        return JSONObject().apply {
            put("words", words); put("bank", JSONArray(bank.map { it.lowercase() })); put("settings", settings)
        }
    }

    fun savePending(json: String) {
        JSONArray(json) // validate
        writableDatabase.insertWithOnConflict("pending", null, ContentValues().apply { put("id", 1); put("json", json) }, SQLiteDatabase.CONFLICT_REPLACE)
    }

    /** results: list of {key, ok}, applied in order (one session). */
    fun applyResults(results: JSONArray) {
        val today = LocalDate.now().toString()
        val db = writableDatabase
        db.beginTransaction()
        try {
            for (i in 0 until results.length()) {
                val r = results.optJSONObject(i) ?: continue
                val key = r.optString("key")
                if (r.optBoolean("ok")) db.execSQL("UPDATE words SET correct=correct+1, streak=streak+1, bm_correct=bm_correct+bookmark, last=? WHERE key=?", arrayOf(today, key))
                else db.execSQL("UPDATE words SET wrong=wrong+1, streak=0, bm_correct=0, last=? WHERE key=?", arrayOf(today, key))
            }
            db.delete("pending", null, null)
            db.setTransactionSuccessful()
        } finally { db.endTransaction() }
    }

    fun bookmark(key: String, on: Boolean) {
        writableDatabase.execSQL("UPDATE words SET bookmark=? WHERE key=?", arrayOf<Any>(if (on) 1 else 0, key))
    }

    /** Progress as CSV (opens in Excel). */
    fun exportCsv(): String {
        val sb = StringBuilder("\uFEFFWord,Source,Correct,Wrong,Streak,Bookmarked,Last seen\n")
        readableDatabase.rawQuery("SELECT word,correct,wrong,streak,bookmark,last FROM words WHERE correct+wrong>0 OR bookmark=1 ORDER BY wrong DESC", null).use { c ->
            while (c.moveToNext()) sb.append("${c.getString(0)},IELTS,${c.getInt(1)},${c.getInt(2)},${c.getInt(3)},${if (c.getInt(4) == 1) "★" else ""},${c.getString(5)}\n")
        }
        return sb.toString()
    }

    // ---------- offline dictionary (WordNet + CMUdict), bundled as assets/dict.db ----------
    private val dict: SQLiteDatabase? by lazy {
        try {
            val f = File(ctx.noBackupFilesDir, "dict.db")
            val ver = ctx.packageManager.getPackageInfo(ctx.packageName, 0).lastUpdateTime.toString()
            if (!f.exists() || getMeta("dict_ver") != ver) {
                ctx.assets.open("dict.db").use { i -> f.outputStream().use { o -> i.copyTo(o) } }
                setMeta("dict_ver", ver)
            }
            SQLiteDatabase.openDatabase(f.path, null, SQLiteDatabase.OPEN_READONLY)
        } catch (e: Exception) { null }   // dictionary not bundled: definitions are simply not shown
    }

    fun define(word: String): JSONObject? {
        val d = dict ?: return null
        val w = word.lowercase().trim()
        val forms = listOf(w) + listOf(1 to "", 2 to "", 3 to "", 3 to "y", 3 to "e", 2 to "e")
            .filter { (n, _) -> w.length > n + 2 }.map { (n, e) -> w.dropLast(n) + e }
        val ipa = d.rawQuery("SELECT ipa FROM d WHERE key=?", arrayOf(w)).use { if (it.moveToFirst()) it.getString(0) ?: "" else "" }
        for (f in forms) {   // exact word first, then simple base forms (rhythms -> rhythm)
            d.rawQuery("SELECT pos, def, ex, ipa FROM d WHERE key=? AND def<>''", arrayOf(f)).use {
                if (it.moveToFirst()) return JSONObject().apply {
                    put("pos", it.getString(0)); put("def", it.getString(1)); put("ex", it.getString(2))
                    put("ipa", ipa.ifEmpty { it.getString(3) ?: "" })
                }
            }
        }
        return if (ipa.isNotEmpty()) JSONObject().apply { put("pos", ""); put("def", ""); put("ex", ""); put("ipa", ipa) } else null
    }
}
