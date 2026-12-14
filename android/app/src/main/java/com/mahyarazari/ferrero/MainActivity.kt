package com.mahyarazari.ferrero

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.webkit.WebViewAssetLoader
import java.io.ByteArrayInputStream

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var store: Store
    private lateinit var speech: Speech

    @SuppressLint("SetJavaScriptEnabled", "JavascriptInterface")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        store = Store(this).also { it.init() }
        speech = Speech(this) { runOnUiThread { if (::web.isInitialized) web.evaluateJavascript("window.onVoicesReady&&onVoicesReady()", null) } }

        // UI files are served from the APK only, under a fixed https origin; every other request is refused.
        val loader = WebViewAssetLoader.Builder().addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this)).build()
        web = WebView(this)
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = false
            allowFileAccess = false
            allowContentAccess = false
            @Suppress("DEPRECATION") allowFileAccessFromFileURLs = false
            @Suppress("DEPRECATION") allowUniversalAccessFromFileURLs = false
            javaScriptCanOpenWindowsAutomatically = false
            setSupportMultipleWindows(false)
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            cacheMode = WebSettings.LOAD_NO_CACHE
            setGeolocationEnabled(false)
            mediaPlaybackRequiresUserGesture = true
            textZoom = 100
        }
        web.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, req: WebResourceRequest): WebResourceResponse =
                if (req.url.host == HOST) loader.shouldInterceptRequest(req.url) ?: denied() else denied()
            override fun shouldOverrideUrlLoading(view: WebView, req: WebResourceRequest) = req.url.host != HOST
        }
        web.addJavascriptInterface(Bridge(store, speech, this), "Ferrero")
        setContentView(web)
        applyBars(store.getMeta("theme") == "dark")
        web.loadUrl("https://$HOST/assets/ui/index.html")
    }

    /** Status / navigation bar colours follow the app theme (cream or navy). */
    fun applyBars(dark: Boolean) {
        val c = if (dark) 0xFF0D1226.toInt() else 0xFFF5EFDF.toInt()
        window.statusBarColor = c; window.navigationBarColor = c; web.setBackgroundColor(c)
        var f = window.decorView.systemUiVisibility
        f = if (dark) f and android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR.inv() else f or android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
        @Suppress("DEPRECATION") window.decorView.systemUiVisibility = f
    }

    private fun denied() = WebResourceResponse("text/plain", "utf-8", 403, "Forbidden", emptyMap(), ByteArrayInputStream(ByteArray(0)))

    /** Lets the user pick where to save the CSV (system file picker, no storage permission needed). */
    fun exportProgress() {
        startActivityForResult(Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE); type = "text/csv"; putExtra(Intent.EXTRA_TITLE, "spelling-progress.csv")
        }, EXPORT)
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        val uri: Uri = data?.data ?: return
        if (requestCode != EXPORT || resultCode != RESULT_OK) return
        try {
            contentResolver.openOutputStream(uri)?.use { it.write(store.exportCsv().toByteArray()) }
            Toast.makeText(this, "Progress exported", Toast.LENGTH_SHORT).show()
        } catch (e: Exception) { Toast.makeText(this, "Could not save the file", Toast.LENGTH_SHORT).show() }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        web.evaluateJavascript("window.onBack?onBack():false") { handled -> if (handled != "true") @Suppress("DEPRECATION") super.onBackPressed() }
    }

    override fun onDestroy() { speech.shutdown(); web.destroy(); store.close(); super.onDestroy() }

    companion object { const val HOST = "appassets.androidplatform.net"; const val EXPORT = 7 }
}
