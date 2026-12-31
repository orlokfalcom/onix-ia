package com.onix.cell

import android.Manifest
import android.annotation.SuppressLint
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.webkit.PermissionRequest
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat

/**
 * ONIX Android APK — Perfil Usuário + Célula P2P de Processamento
 *
 * Descobre automaticamente a célula ONIX principal na rede Wi-Fi (UDP 8766
 * assinado com HMAC-SHA256), solicita permissão RECORD_AUDIO em runtime e
 * autoriza captura de microfone no WebView via onPermissionRequest.
 */
class MainActivity : AppCompatActivity() {

    private var pendingWebPermission: PermissionRequest? = null
    private var webView: WebView? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        startService(Intent(this, MeshCellService::class.java))

        val wv = WebView(this)
        webView = wv
        val settings: WebSettings = wv.settings
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.mediaPlaybackRequiresUserGesture = false
        wv.webViewClient = WebViewClient()
        wv.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: PermissionRequest) {
                runOnUiThread {
                    val wantsAudio = request.resources.contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)
                    if (!wantsAudio) {
                        request.deny()
                        return@runOnUiThread
                    }
                    val granted = ContextCompat.checkSelfPermission(
                        this@MainActivity,
                        Manifest.permission.RECORD_AUDIO
                    ) == PackageManager.PERMISSION_GRANTED
                    if (granted) {
                        request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
                    } else {
                        pendingWebPermission = request
                        ActivityCompat.requestPermissions(
                            this@MainActivity,
                            arrayOf(Manifest.permission.RECORD_AUDIO),
                            REQ_AUDIO
                        )
                    }
                }
            }
        }
        setContentView(wv)

        MeshCellService.onMasterDiscovered = { discoveredUrl ->
            runOnUiThread {
                if (wv.url != discoveredUrl) {
                    wv.loadUrl(discoveredUrl)
                }
            }
        }

        val peerUrl = MeshCellService.discoveredMasterUrl ?: "http://192.168.1.12:8765"
        wv.loadUrl(peerUrl)
    }

    override fun onDestroy() {
        MeshCellService.onMasterDiscovered = null
        pendingWebPermission?.deny()
        pendingWebPermission = null
        webView?.stopLoading()
        webView?.destroy()
        webView = null
        super.onDestroy()
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_AUDIO) {
            val granted = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
            pendingWebPermission?.let { req ->
                if (granted) req.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) else req.deny()
            }
            pendingWebPermission = null
        }
    }

    companion object {
        private const val REQ_AUDIO = 1001
    }
}
