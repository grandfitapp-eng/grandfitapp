use std::sync::Arc;

use sqlx::PgPool;

use crate::config::Config;
use crate::modules::mailer::Mailer;
use crate::modules::off_client::OffClient;
use crate::modules::push::PushSender;
use crate::modules::search_indexer::SearchIndexer;

#[derive(Clone)]
pub struct AppState {
    pub pool: PgPool,
    pub config: Arc<Config>,
    pub indexer: SearchIndexer,
    pub off_client: OffClient,
    pub mailer: Mailer,
    /// `None` quando o servidor não tem chaves VAPID configuradas.
    pub push: Option<PushSender>,
}

impl AppState {
    pub fn new(pool: PgPool, config: Config) -> anyhow::Result<Self> {
        let indexer = SearchIndexer::new(config.meili_url.clone(), config.meili_master_key.clone());
        let off_client = OffClient::new(
            config.off_base_url.clone(),
            config.off_user_agent.clone(),
            config.off_timeout,
            config.off_max_concurrency,
        );
        let mailer = Mailer::new(config.email.clone());
        let push = config.push.as_ref().map(PushSender::new).transpose()?;
        Ok(Self {
            pool,
            config: Arc::new(config),
            indexer,
            off_client,
            mailer,
            push,
        })
    }
}
