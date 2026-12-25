pub mod app;
pub mod config;
pub mod error;
pub mod idempotency;
pub mod modules;
pub mod rate_limit;
pub mod seed;
pub mod state;

use anyhow::Result;
use sqlx::PgPool;

pub async fn run_migrations_and_seed(pool: &PgPool, index_foods: bool) -> Result<()> {
    sqlx::migrate!("./migrations").run(pool).await?;
    seed::run_seed(pool, index_foods).await?;
    Ok(())
}
