# syntax=docker/dockerfile:1.7

FROM rust:1.86-slim-bookworm AS builder
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config libssl-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Dependency caching layer
COPY Cargo.toml Cargo.lock ./
RUN mkdir -p src && echo 'fn main() {}' > src/main.rs && echo '' > src/lib.rs
RUN cargo build --release --locked || true

# Copy full source, migrations and embedded TACO/MET seed data
COPY src ./src
COPY migrations ./migrations
COPY data ./data

RUN cargo build --release --locked --bin grandfit-api && \
    cp /app/target/release/grandfit-api /app/grandfit-api && \
    strip /app/grandfit-api

FROM debian:bookworm-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1001 grandfit \
    && useradd --uid 1001 --gid 1001 --shell /usr/sbin/nologin --create-home grandfit

WORKDIR /app
COPY --from=builder --chown=grandfit:grandfit /app/grandfit-api /app/grandfit-api

USER 1001:1001
ENV API_HOST=0.0.0.0 \
    API_PORT=8080 \
    RUST_LOG=grandfit_api=info,tower_http=info

EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8080/health/live || exit 1

ENTRYPOINT ["/app/grandfit-api"]
