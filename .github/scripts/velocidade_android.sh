#!/usr/bin/env bash
# Mede a velocidade (medida) ou gera o perfil de abertura (perfil) no celular virtual já ligado.
set -euo pipefail
tipo=$1
classe=$([ "$tipo" = perfil ] && echo PerfilDeAbertura || echo Velocidade)
mkdir -p resultado
adb install -r "$(ls android/app/build/outputs/apk/"$tipo"/*.apk)"
adb install -r "$(ls android/velocidade/build/outputs/apk/"$tipo"/*.apk)"
adb shell am instrument -w -r -e class "app.grandfit.velocidade.$classe" -e androidx.benchmark.suppressErrors EMULATOR \
  app.grandfit.velocidade/androidx.test.runner.AndroidJUnitRunner | tee resultado/saida.txt | grep -vE '^INSTRUMENTATION_STATUS: (class|current|id|numtests|stream)='
adb pull /sdcard/Android/media/app.grandfit.velocidade resultado/ || true
adb logcat -d '*:E' | grep -E 'AndroidRuntime|grandfit' | tail -n 60 > resultado/erros.txt || true
grep -q '^OK (' resultado/saida.txt
