package dev.teardown3d.app

import android.annotation.SuppressLint
import android.app.Activity
import android.app.DownloadManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.view.View
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.core.content.FileProvider
import java.io.File

/**
 * Teardown3D: a thin native shell around the teardown3d app server (t3d_server.py on the GPU host, private network only).
 *  - The UI, job queue, library and the three.js viewers are served by that host (app/server/t3d_server.py),
 *    so the UI improves without reinstalling the app.
 *  - Native parts: the auth cookie, camera/gallery capture for <input type=file>, "Share → Teardown3D",
 *    opening order/source links in the browser, CAD downloads, and an offline screen.
 */
class MainActivity : Activity() {

    private lateinit var web: WebView
    private val base: Uri = Uri.parse(BuildConfig.T3D_BASE)
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private var cameraUri: Uri? = null
    private var pendingShare: Uri? = null

    companion object {
        private const val REQ_FILE = 41
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG)

        val cookies = CookieManager.getInstance()
        cookies.setAcceptCookie(true)
        if (BuildConfig.T3D_TOKEN.isNotEmpty()) {
            cookies.setCookie(BuildConfig.T3D_BASE, "t3d=${BuildConfig.T3D_TOKEN}; Path=/; Max-Age=31536000")
            cookies.flush()
        }

        web = WebView(this).apply {
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
            setBackgroundColor(0xFF0E1116.toInt())
            overScrollMode = View.OVER_SCROLL_NEVER
            with(settings) {
                javaScriptEnabled = true
                domStorageEnabled = true
                mediaPlaybackRequiresUserGesture = false
                cacheMode = WebSettings.LOAD_DEFAULT
                setSupportMultipleWindows(false)   // target=_blank stays in this WebView → shouldOverrideUrlLoading
                builtInZoomControls = false
                loadWithOverviewMode = true
                useWideViewPort = true
            }
            addJavascriptInterface(Bridge(), "T3D")
            webViewClient = Client()
            webChromeClient = Chrome()
            setDownloadListener { url, ua, disposition, mime, _ -> download(url, ua, disposition, mime) }
        }
        setContentView(web)

        pendingShare = sharedImage(intent)
        if (savedInstanceState != null) web.restoreState(savedInstanceState) else web.loadUrl(BuildConfig.T3D_BASE)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        sharedImage(intent)?.let { pendingShare = it; web.loadUrl(BuildConfig.T3D_BASE) }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        web.saveState(outState)
    }

    private fun sharedImage(i: Intent?): Uri? {
        if (i?.action != Intent.ACTION_SEND) return null
        @Suppress("DEPRECATION")
        return if (Build.VERSION.SDK_INT >= 33) i.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
        else i.getParcelableExtra(Intent.EXTRA_STREAM) as? Uri
    }

    private fun isOurs(u: Uri) = u.scheme == base.scheme && u.host == base.host && u.port == base.port

    private fun openExternal(u: Uri) {
        try {
            startActivity(Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE))
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(this, "No app can open $u", Toast.LENGTH_SHORT).show()
        }
    }

    private fun download(url: String, ua: String, disposition: String?, mime: String?) {
        val name = URLUtil.guessFileName(url, disposition, mime)
        val req = DownloadManager.Request(Uri.parse(url))
            .addRequestHeader("Cookie", CookieManager.getInstance().getCookie(url) ?: "")
            .addRequestHeader("User-Agent", ua)
            .setTitle(name)
            .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
            .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "Teardown3D/$name")
        (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(req)
        Toast.makeText(this, "Downloading $name to Download/Teardown3D", Toast.LENGTH_SHORT).show()
    }

    inner class Bridge {
        @JavascriptInterface
        fun retry() = runOnUiThread { web.loadUrl(BuildConfig.T3D_BASE) }

        @JavascriptInterface
        fun isApp() = true
    }

    inner class Client : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val u = request.url
            if (u.scheme == "file" || isOurs(u)) return false
            openExternal(u)                     // order links, sources, web searches → the browser
            return true
        }

        override fun onPageFinished(view: WebView, url: String) {
            val share = pendingShare ?: return
            if (!url.startsWith(BuildConfig.T3D_BASE)) return
            pendingShare = null
            uploadShared(share)
        }

        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
            if (request.isForMainFrame && isOurs(request.url)) {
                view.loadUrl("file:///android_asset/offline.html#" + Uri.encode(error.description.toString()))
            }
        }
    }

    /** "Share → Teardown3D": upload the image natively (a page can't open its file chooser without a tap). */
    private fun uploadShared(uri: Uri) {
        Toast.makeText(this, "Uploading photo…", Toast.LENGTH_SHORT).show()
        Thread {
            val msg = try {
                val bytes = contentResolver.openInputStream(uri)!!.use { it.readBytes() }
                val c = java.net.URL(BuildConfig.T3D_BASE + "api/jobs").openConnection() as java.net.HttpURLConnection
                c.requestMethod = "POST"; c.doOutput = true; c.connectTimeout = 15000; c.readTimeout = 60000
                c.setRequestProperty("Content-Type", "image/jpeg")
                c.setRequestProperty("Cookie", CookieManager.getInstance().getCookie(BuildConfig.T3D_BASE) ?: "")
                c.outputStream.use { it.write(bytes) }
                val body = (if (c.responseCode < 400) c.inputStream else c.errorStream).bufferedReader().readText()
                val id = org.json.JSONObject(body).optString("id")
                if (c.responseCode == 201 && id.isNotEmpty()) {
                    runOnUiThread { web.loadUrl(BuildConfig.T3D_BASE + "#/job/" + id) }; null
                } else org.json.JSONObject(body).optString("error", "upload failed (${c.responseCode})")
            } catch (e: Exception) { "upload failed: ${e.message}" }
            if (msg != null) runOnUiThread { Toast.makeText(this, msg, Toast.LENGTH_LONG).show() }
        }.start()
    }

    inner class Chrome : WebChromeClient() {
        override fun onShowFileChooser(view: WebView, cb: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
            fileCallback?.onReceiveValue(null)
            fileCallback = cb

            val pick = Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*")
            val camera = cameraIntent()
            val intent = when {
                params.isCaptureEnabled && camera != null -> camera
                camera != null -> Intent.createChooser(pick, "Photo of the object").putExtra(Intent.EXTRA_INITIAL_INTENTS, arrayOf(camera))
                else -> pick
            }
            return try {
                startActivityForResult(intent, REQ_FILE); true
            } catch (e: ActivityNotFoundException) {
                fileCallback = null; cb.onReceiveValue(null); false
            }
        }
    }

    private fun cameraIntent(): Intent? {
        val dir = File(cacheDir, "shots").apply { mkdirs() }
        dir.listFiles()?.forEach { if (System.currentTimeMillis() - it.lastModified() > 86_400_000) it.delete() }
        val f = File(dir, "scan-${System.currentTimeMillis()}.jpg")
        val uri = FileProvider.getUriForFile(this, "$packageName.files", f)
        cameraUri = uri
        return Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, uri)
            .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            .takeIf { it.resolveActivity(packageManager) != null }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != REQ_FILE) return
        val cb = fileCallback ?: return
        fileCallback = null
        if (resultCode != RESULT_OK) { cb.onReceiveValue(null); return }
        val picked = data?.data
        val result = when {
            picked != null -> picked                                   // gallery / document picker
            cameraUri != null && File(cacheDir, "shots/" + cameraUri!!.lastPathSegment).length() > 0 -> cameraUri
            else -> null
        }
        cb.onReceiveValue(result?.let { arrayOf(it) })
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (web.url?.startsWith("file:") == true) { web.loadUrl(BuildConfig.T3D_BASE); return }
        if (web.canGoBack()) web.goBack() else super.onBackPressed()
    }

    override fun onDestroy() {
        web.destroy()
        super.onDestroy()
    }
}
