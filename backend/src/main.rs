use std::net::SocketAddr;
use std::time::Duration;

use anyhow::{Context, Result};
use sqlx::postgres::PgPoolOptions;
use tokio::net::TcpListener;
use tracing_subscriber::EnvFilter;

use grandfit_api::app::build_router;
use grandfit_api::config::Config;
use grandfit_api::run_migrations_and_seed;
use grandfit_api::state::AppState;

async fn shutdown_signal() {
    let ctrl_c = async {
        if let Err(err) = tokio::signal::ctrl_c().await {
            tracing::error!(error = %err, "failed to install Ctrl+C handler");
        }
    };

    #[cfg(unix)]
    let terminate = async {
        match tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()) {
            Ok(mut sig) => {
                sig.recv().await;
            }
            Err(err) => {
                tracing::error!(error = %err, "failed to install SIGTERM handler");
            }
        }
    };

    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();

    tokio::select! {
        () = ctrl_c => {},
        () = terminate => {},
    }
    tracing::info!("shutdown signal received, draining connections");
}

#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::fmt()
        .with_env_filter(
            EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| EnvFilter::new("grandfit_api=info,tower_http=info")),
        )
        .json()
        .init();

    let config = Config::from_env()?;
    let addr: SocketAddr = format!("{}:{}", config.api_host, config.api_port)
        .parse()
        .context("API_HOST/API_PORT inválidos")?;

    let pool = PgPoolOptions::new()
        .max_connections(20)
        .acquire_timeout(Duration::from_secs(5))
        .connect(&config.database_url)
        .await
        .context("falha ao conectar ao PostgreSQL")?;

    let state = AppState::new(pool.clone(), config)?;
    run_migrations_and_seed(&pool, state.indexer.enabled())
        .await
        .context("falha ao rodar migrações/seed")?;

    if state.indexer.enabled() {
        if let Err(err) = state.indexer.ensure_index_configured().await {
            tracing::warn!(error = %err, "Meilisearch indisponível na inicialização (fallback pg_trgm ativo)");
        } else if let Err(err) = state.indexer.drain_outbox_once(&pool).await {
            tracing::warn!(error = %err, "falha ao indexar lote inicial no Meilisearch");
        }

        state.indexer.clone().spawn_background_worker(pool.clone());
    }
    state.mailer.clone().spawn_background_worker(pool.clone());
    tracing::info!(
        email_provider = state.mailer.provider_name(),
        "Email outbox background worker started"
    );

    grandfit_api::idempotency::spawn_cleanup_worker(pool.clone());

    if let Some(push) = state.push.clone() {
        push.spawn_background_worker(pool.clone());
        tracing::info!("Reminder push background worker started");
    } else {
        tracing::warn!("VAPID_PRIVATE_KEY ausente: lembretes por notificação desligados");
    }

    let app = build_router(state);
    let listener = TcpListener::bind(addr)
        .await
        .with_context(|| format!("falha ao abrir porta {addr}"))?;
    tracing::info!(%addr, "GrandFit API listening");

    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await
        .context("erro no servidor HTTP")?;

    Ok(())
}
