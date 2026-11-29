package com.onix.cell

import android.app.Service
import android.content.Intent
import android.os.BatteryManager
import android.os.Build
import android.os.IBinder
import org.json.JSONObject
import java.io.File
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.InetAddress
import java.net.URL
import java.security.MessageDigest
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec
import kotlin.concurrent.thread

/**
 * Serviço P2P de Célula Móvel ONIX (Modo Eco):
 * - Anuncia o celular como célula de processamento na rede LAN (UDP 8766);
 * - Assina todos os pacotes com HMAC-SHA256 (mesma chave do mesh_cluster.py);
 * - Pausa automaticamente se a bateria estiver abaixo de 25%.
 */
class MeshCellService : Service() {

    companion object {
        @Volatile
        var discoveredMasterUrl: String? = null
        private const val UDP_PORT = 8766
        private const val SHARED_SECRET = "onix-p2p-local-key"
    }

    @Volatile
    private var running = false

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!running) {
            running = true
            iniciarDescobertaP2P()
            iniciarAnuncioCelula()
            iniciarSyncHabilidades()
        }
        return START_STICKY
    }

    override fun onDestroy() {
        running = false
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun iniciarDescobertaP2P() {
        thread(isDaemon = true, name = "onix-p2p-rx") {
            try {
                DatagramSocket(UDP_PORT).use { sock ->
                    sock.soTimeout = 2500
                    val buf = ByteArray(4096)
                    while (running) {
                        try {
                            val pkt = DatagramPacket(buf, buf.size)
                            sock.receive(pkt)
                            val json = JSONObject(String(pkt.data, 0, pkt.length, Charsets.UTF_8))
                            if (json.optBoolean("onix_mesh", false)) {
                                val url = json.optString("url", "")
                                if (url.startsWith("http")) {
                                    discoveredMasterUrl = url
                                }
                            }
                        } catch (_: Exception) {
                        }
                    }
                }
            } catch (_: Exception) {
            }
        }
    }

    private fun iniciarAnuncioCelula() {
        thread(isDaemon = true, name = "onix-p2p-tx") {
            val bm = getSystemService(BATTERY_SERVICE) as? BatteryManager
            while (running) {
                val bateria = bm?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) ?: 80
                if (bateria >= 25) {
                    try {
                        val payload = JSONObject()
                        payload.put("onix_mesh", true)
                        payload.put("cell_id", "android_${Build.MODEL.hashCode()}")
                        payload.put("hostname", "Android-${Build.MODEL}")
                        payload.put("os", "Android")
                        payload.put("compute_tier", "mobile_eco")
                        payload.put("score", Runtime.getRuntime().availableProcessors() * 1.5)
                        payload.put("active_tasks", 0)
                        payload.put("ts", System.currentTimeMillis() / 1000.0)
                        payload.put("sig", assinarHmac(payload.toString()))

                        val bytes = payload.toString().toByteArray(Charsets.UTF_8)
                        DatagramSocket().use { s ->
                            s.broadcast = true
                            val pkt = DatagramPacket(bytes, bytes.size, InetAddress.getByName("255.255.255.255"), UDP_PORT)
                            s.send(pkt)
                        }
                    } catch (_: Exception) {
                    }
                }
                Thread.sleep(15_000)
            }
        }
    }

    private fun iniciarSyncHabilidades() {
        thread(isDaemon = true, name = "onix-skill-sync") {
            while (running) {
                val baseUrl = discoveredMasterUrl?.trimEnd('/')
                if (!baseUrl.isNullOrEmpty()) {
                    try {
                        val conn = URL("$baseUrl/api/skills/manifest").openConnection() as HttpURLConnection
                        conn.connectTimeout = 4000
                        conn.readTimeout = 4000
                        conn.requestMethod = "GET"
                        if (conn.responseCode == 200) {
                            val body = conn.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                            File(filesDir, "onix_skills_manifest.json").writeText(body, Charsets.UTF_8)
                        }
                        conn.disconnect()

                        val syncConn = URL("$baseUrl/api/skills/sync").openConnection() as HttpURLConnection
                        syncConn.connectTimeout = 4000
                        syncConn.readTimeout = 4000
                        syncConn.requestMethod = "POST"
                        syncConn.doOutput = true
                        syncConn.setRequestProperty("Content-Type", "application/json")
                        val info = JSONObject()
                        info.put("host", "Android-${Build.MODEL}")
                        info.put("platform", "Android/${Build.SUPPORTED_ABIS.firstOrNull() ?: "arm64"}")
                        info.put("total_capabilities", 1)
                        syncConn.outputStream.use { it.write(info.toString().toByteArray(Charsets.UTF_8)) }
                        syncConn.responseCode
                        syncConn.disconnect()
                    } catch (_: Exception) {
                    }
                }
                Thread.sleep(60_000)
            }
        }
    }

    private fun assinarHmac(msg: String): String {
        val keyBytes = MessageDigest.getInstance("SHA-256").digest(SHARED_SECRET.toByteArray(Charsets.UTF_8))
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(keyBytes, "HmacSHA256"))
        return mac.doFinal(msg.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
    }
}
