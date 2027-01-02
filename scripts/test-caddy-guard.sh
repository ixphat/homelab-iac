#!/usr/bin/env bash
# R-060: on the sites behind Authelia Caddy refuses what another site's page sends, except a plain link; no other site changes. R-080: iam refuses the SAML addresses.
# R-060 usage: scripts/test-caddy-guard.sh <caddy binary> (stub backends)   or   scripts/test-caddy-guard.sh --live <log file> (real sites, no login)
set -uo pipefail
domain=ixphat.xyz
guarded=(home adguard term admin hermes n8n)
open=(vault immich camellia grafana ezb fihnancee cloud status auth iam)
fails=0 port='' net=() work=''

nav=(-H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Dest: document')
frame=(-H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Dest: iframe')
fetch=(-H 'Sec-Fetch-Mode: cors' -H 'Sec-Fetch-Dest: empty')
image=(-H 'Sec-Fetch-Mode: no-cors' -H 'Sec-Fetch-Dest: image')
ws=(--http1.1 -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==')
cross=(-H 'Sec-Fetch-Site: cross-site') same=(-H 'Sec-Fetch-Site: same-site')
own=(-H 'Sec-Fetch-Site: same-origin') typed=(-H 'Sec-Fetch-Site: none')
post=(--data x=1)
evil='Origin: https://evil.example' sister="Origin: https://status.$domain"

check() {
  local want=$1 site=$2 what=$3 got mark=ok; shift 3
  got=$(curl -sS -o /dev/null -m 10 -w '%{http_code}' "${net[@]}" "$@" "https://$site.$domain$port${path:-/}" 2>/dev/null)
  [[ $got =~ ^($want)$ ]] || { mark=BAD; fails=$((fails + 1)); }
  echo "$mark  $site  $got (want $want)  $what"
}

# ADR-036 #7: fihnancee counts login tries per address, so Caddy must replace the address that a visitor claims, and pass Host on unchanged
visitor_address() {
  local got want="127.0.0.1 fihnancee.$domain$port"
  got=$(curl -sS -m 10 "${net[@]}" -H 'X-Forwarded-For: 203.0.113.9' "https://fihnancee.$domain$port/" 2>/dev/null)
  if [ "$got" = "$want" ]; then echo "ok  fihnancee  a claimed address is replaced, Host is unchanged"; return; fi
  echo "BAD  fihnancee  the app gets '$got' (want '$want')"; fails=$((fails + 1))
}

# R-080: authentik's SAML addresses are refused, however they are written
saml_blocked() {
  local path
  for path in /application/saml/x/ /source/saml/x/ //application/saml/x/ /application/%73aml/x/ \
    /APPLICATION/SAML/x/ /application%2Fsaml/x/; do
    check 403 iam "SAML $path" "${post[@]}"
  done
}

guarded_site() {
  local s=$1 pass=$2 me="Origin: https://$1.$domain" o; shift 2
  check 403 "$s" 'fetch from another site' "$@" -H "$evil" "${cross[@]}" "${fetch[@]}"
  check 403 "$s" 'fetch from a sister name' "$@" -H "$sister" "${same[@]}" "${fetch[@]}"
  check 403 "$s" 'image from a sister name, no Origin' "$@" "${same[@]}" "${image[@]}"
  check 403 "$s" 'form POST from another site' "$@" "${post[@]}" -H "$evil" "${cross[@]}" "${nav[@]}"
  check 403 "$s" 'form POST from a sister name, no Origin' "$@" "${post[@]}" "${same[@]}" "${nav[@]}"
  check 403 "$s" 'iframe on another site' "$@" "${cross[@]}" "${frame[@]}"
  check 403 "$s" 'iframe on a sister name' "$@" "${same[@]}" "${frame[@]}"
  check 403 "$s" 'WebSocket from another site' "$@" "${ws[@]}" -H "$evil"
  check 403 "$s" 'WebSocket from a sister name' "$@" "${ws[@]}" -H "$sister" "${same[@]}" -H 'Sec-Fetch-Mode: websocket'
  check 403 "$s" 'Origin null' "$@" "${post[@]}" -H 'Origin: null'
  for o in "https://$s.$domain.evil.example" "https://x$s.$domain" "https://x.$s.$domain" "http://$s.$domain" \
    "https://$s.$domain:444" "https://$s.$domain/" "https://$domain"; do
    check 403 "$s" "look-alike origin $o" "$@" -H "Origin: $o"
  done
  check "$pass" "$s" 'no browser headers (curl, probes)' "$@"
  check "$pass" "$s" 'typed address' "$@" "${typed[@]}" "${nav[@]}"
  check "$pass" "$s" 'link on another site' "$@" "${cross[@]}" "${nav[@]}"
  check "$pass" "$s" 'link or redirect from a sister name' "$@" "${same[@]}" "${nav[@]}"
  check "$pass" "$s" 'HEAD of a link on another site' "$@" -I "${cross[@]}" "${nav[@]}"
  check "$pass" "$s" 'own page: POST' "$@" "${post[@]}" -H "$me" "${own[@]}" "${fetch[@]}"
  check "$pass" "$s" 'own page: WebSocket' "$@" "${ws[@]}" -H "$me" "${own[@]}" -H 'Sec-Fetch-Mode: websocket'
}

open_site() {
  local s=$1 want=$2 base
  base=$(curl -sS -o /dev/null -m 10 -w '%{http_code}' "${net[@]}" "https://$s.$domain$port/" 2>/dev/null)
  [[ $base =~ ^($want)$ ]] || { echo "BAD  $s  $base (want $want)  plain request"; fails=$((fails + 1)); return; }
  check "$base" "$s" 'unguarded: fetch from another site' -H "$evil" "${cross[@]}" "${fetch[@]}"
  check "$base" "$s" 'unguarded: image from a sister name' "${same[@]}" "${image[@]}"
  check "$base" "$s" 'unguarded: iframe on a sister name' "${same[@]}" "${frame[@]}"
  check "$base" "$s" 'unguarded: Origin null' -H 'Origin: null'
}

live() {
  echo "test-caddy-guard: live $(date -Iseconds)"
  for s in "${guarded[@]}"; do guarded_site "$s" '302|303|401'; done
  for s in "${open[@]}"; do open_site "$s" '200|30[1-8]'; done
  saml_blocked
}

stub() {
  local caddy names want up=''
  caddy=$(realpath "$1") work=$(mktemp -d)
  trap 'kill "${pid:-}" 2>/dev/null; rm -rf "$work"' EXIT
  cd "$(dirname "$0")/../ansible" || return 1
  ansible-playbook -i localhost, roles/authelia/tests/render.yml > "$work/render.log" || { cat "$work/render.log"; return 1; }
  names=$(grep -oP '^\thandle @\K\w+' /tmp/passkey-render/caddy-on | grep -v '^foreign_' | sort)
  want=$(printf '%s\n' "${guarded[@]}" "${open[@]}" | sort)
  [ "$names" = "$want" ] || { echo "the Caddyfile's sites differ from this script's two lists"; return 1; }
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 2 -subj /CN=stub -addext subjectAltName=IP:127.0.0.1 \
    -keyout "$work/auth.key" -out "$work/auth.pem" 2>/dev/null || return 1
  sed -E -e "s|^\tacme_dns .*|\tlocal_certs\n\tskip_install_trust\n\tadmin off\n\thttps_port 8443\n\thttp_port 8480\n\tstorage file_system $work/data|" \
    -e 's#https://192\.168\.1\.[0-9]+:[0-9]+#https://127.0.0.1:9102#; s#192\.168\.1\.[0-9]+:[0-9]+#127.0.0.1:9101#' \
    -e "s#/etc/caddy/backend-certs/#$work/#; s#(not remote_ip) .*#\1 127.0.0.1#" /tmp/passkey-render/caddy-on > "$work/Caddyfile"
  cat >> "$work/Caddyfile" <<STUB

http://:9101 {
	respond "{http.request.header.X-Forwarded-For} {http.request.hostport}" 299
}
https://:9102 {
	tls $work/auth.pem $work/auth.key
	@login {
		path /api/authz/forward-auth
		not header Cookie *authelia_session=test*
	}
	redir @login https://auth.$domain/ 302
	respond 200
}
STUB
  export XDG_CONFIG_HOME=$work XDG_DATA_HOME=$work
  "$caddy" run --adapter caddyfile --config "$work/Caddyfile" > "$work/caddy.log" 2>&1 & pid=$!
  port=:8443
  for s in "${guarded[@]}" "${open[@]}"; do net+=(--resolve "$s.$domain:8443:127.0.0.1"); done
  net+=(-k)
  for _ in {1..40}; do
    if curl -s -o /dev/null "${net[@]}" "https://vault.$domain:8443/"; then up=yes; break; fi
    sleep 0.25
  done
  [ -n "$up" ] || { echo 'Caddy did not start:'; tail -20 "$work/caddy.log"; return 1; }
  for s in "${guarded[@]}"; do
    guarded_site "$s" 302
    guarded_site "$s" 299 -H 'Cookie: authelia_session=test'
  done
  for s in "${open[@]}"; do
    up=299
    if [ "$s" = auth ]; then up=200; fi
    open_site "$s" $up
    check $up "$s" 'unguarded: form POST from another site' "${post[@]}" -H "$evil" "${cross[@]}" "${nav[@]}"
    check $up "$s" 'unguarded: WebSocket from another site' "${ws[@]}" -H "$evil"
  done
  visitor_address
  saml_blocked
  path=/application/o/x/ check 299 iam 'OIDC address still reaches authentik'
}

verdict() { if [ "$1" = 0 ] && [ "$fails" = 0 ]; then echo PASS; else echo "FAIL ($fails wrong)"; return 1; fi; }
case ${1-} in
  '') echo "usage: $0 <caddy binary> | --live <log file>" >&2; exit 2 ;;
  --live)
    log=${2:?log file}; mkdir -p "$(dirname "$log")"
    { live; verdict $?; } > "$log" 2>&1; rc=$?
    tail -n 1 "$log"; exit $rc ;;
  *) stub "$1"; verdict $? ;;
esac
