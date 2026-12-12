# ONIX Android APK — Célula de Processamento (Perfil Usuário)

Este projeto gera o aplicativo **`ONIX-Cell-User.apk`** para transformar qualquer smartphone Android em um terminal de **perfil Usuário** + **célula de processamento P2P** da ONIX (com autenticação HMAC-SHA256 na porta UDP `8766` e proteção automática de bateria `< 25%`).

## Opção 1 — Compilar o `.apk` (Android Studio ou Gradle)
1. Abra a pasta `onix_android/` no **Android Studio** (ou instale JDK 17 + Android SDK);
2. Execute `Build > Build Bundle(s) / APK(s) > Build APK(s)` (ou `./gradlew assembleDebug`);
3. Instale o APK gerado em `app/build/outputs/apk/debug/app-debug.apk` no celular.

## Opção 2 — Usar agora mesmo no Android sem instalar SDK (Termux)
No celular Android com **Termux** instalado:
```sh
pkg install python
# Copie o arquivo onix.pyz para o celular e rode:
python onix.pyz --web --host 0.0.0.0 --port 8765
```
O celular entra automaticamente na **Rede Mesh P2P** assinada com HMAC-SHA256 e sincroniza com o PC!
