#!/usr/bin/env bash
# Mede a velocidade (medida) ou gera o perfil de abertura (perfil) no celular virtual já ligado.
set -euo pipefail
tipo=$1
classe=$([ "$tipo" = perfil ] && echo PerfilDeAbertura || echo Velocidade)
mkdir -p resultado
# O celular virtual não tem placa de vídeo: menos pontos por tela, o mesmo tamanho de letra.
adb shell wm size 540x1200
adb shell wm density 210
# Uma conta com o plano pronto: a medição começa no Diário, como no dia a dia.
email="medida-$RANDOM@exemplo.com"
api=http://127.0.0.1:8080/api/v1
acesso=$(curl -sSf "$api/auth/register" --json "{\"email\":\"$email\",\"password\":\"senha-de-teste-123\",\"displayName\":\"Marina\"}" | jq -re .accessToken)
curl -sSf -o /dev/null -X PATCH "$api/profile" -H "Authorization: Bearer $acesso" --json '{"sex":"female","birthDate":"1994-08-22","heightCm":165,"currentWeightKg":68.5,"targetWeightKg":62,"activityLevel":"light","goalType":"lose","trainingDaysPerWeek":3,"onboardingCompleted":true,"recalculate":true}'
adb install -r "$(ls android/app/build/outputs/apk/"$tipo"/*.apk)"
adb install -r "$(ls android/velocidade/build/outputs/apk/"$tipo"/*.apk)"
timeout 1500 adb shell am instrument -w -r -e class "app.grandfit.velocidade.$classe" -e email "$email" -e androidx.benchmark.suppressErrors EMULATOR \
  app.grandfit.velocidade/androidx.test.runner.AndroidJUnitRunner | tee resultado/saida.txt | grep -vE '^INSTRUMENTATION_STATUS: (class|current|id|numtests|stream)=' || true
[ "$(timeout 20 adb get-state 2>/dev/null)" = device ] || { echo "O celular virtual caiu."; free -m; df -h /; sudo dmesg | tail -n 15; exit 1; }
adb pull /sdcard/Android/media/app.grandfit.velocidade resultado/ || true
adb logcat -d '*:W' | grep -E 'AndroidRuntime|grandfit|GrandFit|ANR' | tail -n 200 > resultado/erros.txt || true
grep -q '^OK (' resultado/saida.txt
