FROM rust:1-slim AS game
RUN rustup target add wasm32-unknown-unknown
WORKDIR /src
COPY game .
RUN cargo build --release --target wasm32-unknown-unknown

FROM golang:1.27-alpine AS server
WORKDIR /src
COPY server/go.mod server/go.sum ./
RUN go mod download
COPY server .
COPY --from=game /src/target/wasm32-unknown-unknown/release/game.wasm web/
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /bullethawk .

FROM scratch
COPY --from=server /bullethawk /bullethawk
ENTRYPOINT ["/bullethawk"]
