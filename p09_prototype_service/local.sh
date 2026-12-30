#!/usr/bin/env bash
# Cluster local, sans compte cloud. À lancer depuis la racine du dépôt, sous Linux ou WSL, avec Docker.
#   local.sh creer | construire <version> | versions | deployer [-var ...] | k <commande kubectl> | supprimer
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RACINE="$(dirname "$ICI")"
LOCAL="$ICI/local"            # clés et accès, exclus de git
KIND="${KIND:-kind}"
NOM=fde-p09
CACHE="$HOME/.cache/fde-p09/terraform"  # hors du dépôt : bien plus rapide depuis WSL

noeud() { docker exec -i "$NOM-control-plane" "$@"; }
k() { noeud kubectl "$@"; }

creer() {
  mkdir -p "$LOCAL"
  "$KIND" create cluster --config "$ICI/kind.yaml" --kubeconfig "$LOCAL/kubeconfig" --wait 120s
  # Une clé au hasard par profil. Le cluster ne reçoit que leurs empreintes.
  : > "$LOCAL/cles.txt"
  local json="" profil cle
  for profil in technicien sous_traitant technicien_orion expert_orion; do
    cle="$(openssl rand -hex 24)"
    echo "$profil $cle" >> "$LOCAL/cles.txt"
    json+="${json:+, }\"$(printf %s "$cle" | sha256sum | cut -d' ' -f1)\": \"$profil\""
  done
  echo "{$json}" > "$LOCAL/cles.json"
}

construire() {
  docker build -q -f "$ICI/Dockerfile" -t "assistant:$1" "$RACINE"
  "$KIND" load docker-image "assistant:$1" --name "$NOM"
}

# Trois versions pour les épreuves : 1.0, 1.1, et une 1.2 livrée sans ses documents, qui refuse donc de démarrer.
versions() {
  construire 1.0
  docker tag assistant:1.0 assistant:1.1
  printf 'FROM assistant:1.0\nUSER 0\nRUN rm -r p08_rag_securise/donnees/documents\nUSER 10001:10001\n' \
    | docker build -q -t assistant:1.2-cassee -
  "$KIND" load docker-image assistant:1.1 assistant:1.2-cassee --name "$NOM"
}

tf() {
  mkdir -p "$CACHE"
  docker run --rm --network host --user "$(id -u):$(id -g)" -v "$ICI:/travail" -w /travail/terraform \
    -v "$CACHE:/cache" -e TF_DATA_DIR=/cache \
    -e TF_VAR_kubeconfig=/travail/local/kubeconfig hashicorp/terraform:latest "$@"
}

deployer() {
  [ -d "$CACHE/providers" ] || tf init -input=false -no-color > /dev/null
  if ! k -n assistant get secret cles-clients > /dev/null 2>&1; then
    # L'espace et les clés d'abord : les clés ne passent pas par Terraform, qui les écrirait en clair dans son état.
    tf apply -auto-approve -input=false -no-color -target=kubernetes_namespace_v1.assistant "$@" > /dev/null 2>&1
    k -n assistant create secret generic cles-clients --from-file=cles.json=/dev/stdin < "$LOCAL/cles.json" > /dev/null
  fi
  tf apply -auto-approve -input=false -no-color "$@" | tail -n 2
}

supprimer() {
  "$KIND" delete cluster --name "$NOM"
  rm -rf "$LOCAL" "$CACHE" "$ICI"/terraform/terraform.tfstate*
}

"$@"
