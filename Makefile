.PHONY: run wasm test deploy
wasm:
	cd game && cargo build --release --target wasm32-unknown-unknown
	cp game/target/wasm32-unknown-unknown/release/game.wasm server/web/

run: wasm
	cd server && go run .

test: wasm
	cd game && cargo test --release
	cd server && go vet ./... && go test ./...
	cd worker && npm test

# Publishes to Cloudflare. The token lives outside the project.
deploy: test
	set -a && . $(HOME)/.config/bullet-hawk/cloudflare.env && (cd worker && npx wrangler deploy) && cd site && ../worker/node_modules/.bin/wrangler pages deploy --branch master --commit-dirty=true
