// Custom Caddy with the Cloudflare DNS plugin (ADR-008). Same main as xcaddy generates;
// versions live in go.mod/go.sum, built by scripts/build-caddy.sh.
package main

import (
	caddycmd "github.com/caddyserver/caddy/v2/cmd"

	_ "github.com/caddy-dns/cloudflare"
	_ "github.com/caddyserver/caddy/v2/modules/standard"
)

func main() {
	caddycmd.Main()
}
