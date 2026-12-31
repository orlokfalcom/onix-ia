package com.onix.cell

import android.app.Service
import android.content.Intent
import android.os.BatteryManager
import android.os.Build
import android.os.IBinder
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.URL
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec
import kotlin.concurrent.thread
import kotlin.math.abs

/**
 * Serviço P2P de Célula Móvel ONIX (Modo Eco):
 * - Anuncia o celular como célula de processamento na rede LAN (UDP 8766);
 * - Assina e valida todos os pacotes com HMAC-SHA256 em JSON canônico ordenado
 *   (compatível com mesh_cluster.py);
 * - Pausa automaticamente se a bateria estiver abaixo de 25%.
 */
class MeshCellService : Service() {

    companion object {
        @Volatile
        var discoveredMasterUrl: String? = null

        @Volatile
        var onMasterDiscovered: ((String) -> Unit)? = null

        private const val UDP_PORT = 8766
        private const val SHARED_SECRET = "onix-p2p-local-key"
        private const val MAX_PACKET_AGE_S = 120.0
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
                DatagramSocket(null).use { sock ->
                    sock.reuseAddress = true
                    sock.bind(InetSocketAddress(UDP_PORT))
                    sock.soTimeout = 2500
                    val buf = ByteArray(4096)
                    while (running) {
                        try {
                            val pkt = DatagramPacket(buf, buf.size)
                            sock.receive(pkt)
                            val json = JSONObject(String(pkt.data, 0, pkt.length, Charsets.UTF_8))
                            if (json.optBoolean("onix_mesh", false) && verificarPacoteHmac(json)) {
                                val url = json.optString("url", "")
                                if (url.startsWith("http://") || url.startsWith("https://")) {
                                    val mudou = discoveredMasterUrl != url
                                    discoveredMasterUrl = url
                                    if (mudou) {
                                        onMasterDiscovered?.invoke(url)
                                    }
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
                        assinarPayload(payload)

                        val bytes = payload.toString().toByteArray(Charsets.UTF_8)
                        DatagramSocket().use { s ->
                            s.broadcast = true
                            val pkt = DatagramPacket(bytes, bytes.size, InetAddress.getByName("255.255.255.255"), UDP_PORT)
                            s.send(pkt)
                        }
                    } catch (_: Exception) {
                    }
                }
                try {
                    Thread.sleep(15_000)
                } catch (_: InterruptedException) {
                    break
                }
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
                        try {
                            conn.connectTimeout = 4000
                            conn.readTimeout = 4000
                            conn.requestMethod = "GET"
                            if (conn.responseCode == 200) {
                                val body = conn.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                                File(filesDir, "onix_skills_manifest.json").writeText(body, Charsets.UTF_8)
                            }
                        } finally {
                            conn.disconnect()
                        }

                        val syncConn = URL("$baseUrl/api/skills/sync").openConnection() as HttpURLConnection
                        try {
                            syncConn.connectTimeout = 4000
                            syncConn.readTimeout = 4000
                            syncConn.requestMethod = "POST"
                            syncConn.doOutput = true
                            syncConn.setRequestProperty("Content-Type", "application/json")
                            val info = JSONObject()
                            info.put("host", "Android-${Build.MODEL}")
                            info.put("platform", "Android/${Build.SUPPORTED_ABIS.firstOrNull() ?: "arm64"}")
                            info.put("total_capabilities", 1)
                            assinarPayload(info)
                            syncConn.outputStream.use { it.write(info.toString().toByteArray(Charsets.UTF_8)) }
                            syncConn.responseCode
                        } finally {
                            syncConn.disconnect()
                        }
                    } catch (_: Exception) {
                    }
                }
                try {
                    Thread.sleep(60_000)
                } catch (_: InterruptedException) {
                    break
                }
            }
        }
    }

    private fun assinarPayload(payload: JSONObject) {
        if (!payload.has("nonce")) {
            val rnd = ByteArray(8)
            SecureRandom().nextBytes(rnd)
            payload.put("nonce", rnd.joinToString("") { "%02x".format(it) })
        }
        if (!payload.has("ts")) {
            payload.put("ts", (System.currentTimeMillis() / 10L) / 100.0)
        }
        payload.remove("sig")
        val canonico = canonicalJsonObject(payload)
        payload.put("sig", assinarHmac(canonico))
    }

    private fun verificarPacoteHmac(payload: JSONObject): Boolean {
        val sig = payload.optString("sig", "")
        val ts = payload.optDouble("ts", Double.NaN)
        if (sig.isEmpty() || ts.isNaN()) return false
        val agoraS = System.currentTimeMillis() / 1000.0
        if (abs(agoraS - ts) > MAX_PACKET_AGE_S) return false
        val esperado = assinarHmac(canonicalJsonObject(payload, omitSig = true))
        return MessageDigest.isEqual(
            sig.toByteArray(Charsets.UTF_8),
            esperado.toByteArray(Charsets.UTF_8)
        )
    }

    private fun canonicalJsonValue(v: Any?): String {
        return when (v) {
            null, JSONObject.NULL -> "null"
            is JSONObject -> canonicalJsonObject(v, omitSig = false)
            is JSONArray -> {
                val sb = StringBuilder("[")
                for (i in 0 until v.length()) {
                    if (i > 0) sb.append(',')
                    sb.append(canonicalJsonValue(v.get(i)))
                }
                sb.append(']').toString()
            }
            is String -> JSONObject.quote(v)
            is Boolean, is Int, is Long -> v.toString()
            is Double, is Float -> v.toString()
            else -> JSONObject.quote(v.toString())
        }
    }

    private fun canonicalJsonObject(obj: JSONObject, omitSig: Boolean = true): String {
        val keys = mutableListOf<String>()
        val it = obj.keys()
        while (it.hasNext()) {
            val k = it.next()
            if (omitSig && k == "sig") continue
            keys.add(k)
        }
        keys.sort()
        val sb = StringBuilder("{")
        for ((idx, k) in keys.withIndex()) {
            if (idx > 0) sb.append(',')
            sb.append(JSONObject.quote(k))
            sb.append(':')
            sb.append(canonicalJsonValue(obj.get(k)))
        }
        sb.append('}')
        return sb.toString()
    }

    private fun assinarHmac(msg: String): String {
        val keyBytes = MessageDigest.getInstance("SHA-256").digest(SHARED_SECRET.toByteArray(Charsets.UTF_8))
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(keyBytes, "HmacSHA256"))
        return mac.doFinal(msg.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
    }
}
