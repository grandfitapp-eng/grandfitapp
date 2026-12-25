#!/usr/bin/env bash
# Roda uma parte dos testes do app Android no celular virtual já ligado.
# Uso: android_celular.sh <parte>
set -euo pipefail
parte=$1
app=app.grandfit.teste
mkdir -p capturas

# Tela pequena de propósito: 360 x 640 pontos. Se couber aqui, cabe nos outros.
if [ "$parte" = leitor ]; then # no Android 16 o leitor derruba o desenho rápido do celular virtual: vai no lento
  adb shell wm size 720x1280
  adb shell wm density 320
else
  adb shell wm size 1080x1920
  adb shell wm density 480
fi
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put secure immersive_mode_confirmations confirmed
adb shell setprop persist.sys.timezone America/Sao_Paulo || true
adb install -r -g pacotes/app-debug.apk
adb install -r pacotes/app-debug-androidTest.apk
curl -sf http://127.0.0.1:8081/health/ready > /dev/null

rodar() { # classe [prefixo das fotos]
  echo "::group::$1 ${2:-}"
  timeout 900 adb shell am instrument -w -r -e class "app.grandfit.$1" ${2:+-e prefixo "$2"} "$app.test/androidx.test.runner.AndroidJUnitRunner" | tee -a "capturas/$parte.txt" | grep -vE '^INSTRUMENTATION_STATUS: (class|current|id|numtests|stream)=|^$' || true
  echo "::endgroup::"
  if ! tail -n 40 "capturas/$parte.txt" | grep -q '^OK ('; then falhou=1; fi
}

# Se o celular virtual cair no meio, a rodada termina na hora em vez de ficar esperando por ele.
vivo() { [ "$(timeout 20 adb get-state 2>/dev/null)" = device ]; }

falhou=0
adb logcat -c || true
case $parte in
  primeiro-uso) rodar PrimeiroUsoTest ;;
  treino)
    rodar TreinoTest
    rodar LembreteTest
    ;;
  leitor) rodar LeitorTest ;;
  sem-internet)
    rodar SemInternetTest#parte1_registrarSemInternet
    adb shell am force-stop "$app"
    rodar SemInternetTest#parte2_reabrirSemInternetEDepoisConectar
    ;;
  nomes) rodar NomesTest ;;
  nomes-letra-grande)
    adb shell settings put system font_scale 1.3
    rodar NomesTest letra-grande-
    ;;
esac
if ! vivo; then echo "O celular virtual caiu."; exit 1; fi
adb pull "/sdcard/Android/media/$app/capturas" capturas/ > /dev/null 2>&1 || true
adb logcat -d -v brief '*:E' | grep -E "AndroidRuntime|TestRunner|GrandFit|CameraX|CameraValidator|$app" | tail -n 200 > capturas/erros.txt || true
if [ "$falhou" = 1 ]; then grep -E "AndroidRuntime" capturas/erros.txt | head -n 30 || true; fi
exit "$falhou"
