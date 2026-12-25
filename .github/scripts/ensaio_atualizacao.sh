#!/usr/bin/env bash
# Cria uma conta com dados na versão anterior, troca para a nova no mesmo banco e confere que tudo continua lá.
set -euo pipefail
api=http://127.0.0.1:18299
anterior=$(gh release list --limit 50 --json tagName,createdAt --jq '[.[] | select(.tagName | startswith("shared-"))] | sort_by(.createdAt) | last | .tagName // empty')
[ -n "$anterior" ] || { echo "::warning::Primeira versão deste repositório: não há anterior para ensaiar a atualização."; exit 0; }
echo "De $anterior para $GRANDFIT_TAG"
gh release download "$anterior" --pattern imagem.tar.gz --dir anterior
gunzip -c anterior/imagem.tar.gz | docker load

docker network create ensaio >/dev/null
docker run -d --name ensaio-db --network ensaio -e POSTGRES_USER=grandfit -e POSTGRES_PASSWORD=ensaio -e POSTGRES_DB=grandfit postgres:17-alpine >/dev/null
timeout 60 bash -c 'until docker exec ensaio-db pg_isready -h 127.0.0.1 -U grandfit >/dev/null 2>&1; do sleep 1; done'
segredo=$(openssl rand -hex 32)

subir() {
  docker rm -f ensaio-api >/dev/null 2>&1 || true
  docker run -d --name ensaio-api --network ensaio -p 127.0.0.1:18299:8080 \
    -e DATABASE_URL=postgres://grandfit:ensaio@ensaio-db:5432/grandfit -e JWT_SECRET="$segredo" \
    -e EMAIL_PROVIDER=log -e MEILI_URL= "grandfit-api:$1" >/dev/null
  timeout 120 bash -c "until curl -sf $api/health/ready; do sleep 1; done" || { docker logs ensaio-api; exit 1; }
  echo
}
pedir() { curl -sS --fail-with-body -H 'content-type: application/json' "$@"; }
conta='{"email":"ensaio@grandfit.test","password":"SenhaSegura123!","displayName":"Pessoa Ensaio"}'

subir "$anterior"
token=$(pedir -d "$conta" $api/api/v1/auth/register | jq -r .accessToken)
pedir -H "authorization: Bearer $token" -X PUT -d '{"weightKg":81.5}' "$api/api/v1/weights/$(date +%F)" >/dev/null

subir "$GRANDFIT_TAG"
token=$(pedir -d "$conta" $api/api/v1/auth/login | jq -r .accessToken)
pedir -H "authorization: Bearer $token" $api/api/v1/weights | grep -q '81.5'
pedir -H "authorization: Bearer $token" $api/api/v1/profile | jq -e '.displayName == "Pessoa Ensaio"'
if docker logs ensaio-api 2>&1 | grep '"ERROR"'; then exit 1; fi
echo "Conta e dados preservados."
