use axum::Json;
use axum::extract::{Path, Query, State};
use axum::http::StatusCode;
use chrono::{DateTime, Utc};
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FeedQuery {
    pub scope: Option<String>,
    pub limit: Option<i64>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct CommunityCommentDto {
    pub id: Uuid,
    pub author_id: Uuid,
    pub author_name: String,
    pub body: String,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct CommunityPostDto {
    pub id: Uuid,
    pub author_id: Uuid,
    pub author_name: String,
    pub author_initials: String,
    pub kind: String,
    pub caption: String,
    pub meal_label: Option<String>,
    pub kcal: Option<i32>,
    pub protein_g: Option<f64>,
    pub photo_data: Option<String>,
    pub visibility: String,
    pub likes_count: i64,
    pub liked_by_me: bool,
    pub comments_count: i64,
    pub is_mine: bool,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct JournalSummaryDto {
    pub posts_count: i64,
    pub followers_count: i64,
    pub following_count: i64,
    pub social_privacy: String,
    pub initial_weight_kg: f64,
    pub current_weight_kg: f64,
    pub target_weight_kg: Option<f64>,
    pub posts: Vec<CommunityPostDto>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct AlbumPhotoDto {
    pub post_id: Uuid,
    pub meal_label: Option<String>,
    pub caption: String,
    pub kcal: Option<i32>,
    pub photo_data: String,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PersonDto {
    pub id: Uuid,
    pub display_name: String,
    pub initials: String,
    pub bio: Option<String>,
    pub goal_type: String,
    pub is_following: bool,
    pub posts_count: i64,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreatePostInput {
    pub id: Option<Uuid>,
    pub kind: Option<String>,
    pub caption: String,
    pub meal_label: Option<String>,
    pub kcal: Option<i32>,
    pub protein_g: Option<f64>,
    pub photo_data: Option<String>,
    pub visibility: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct CreateCommentInput {
    pub body: String,
}

#[derive(Debug, Deserialize)]
pub struct ReportPostInput {
    pub reason: String,
}

#[derive(Debug, Deserialize)]
pub struct PeopleQuery {
    pub q: Option<String>,
}

#[derive(Debug, FromRow)]
struct PostRow {
    id: Uuid,
    user_id: Uuid,
    author_name: String,
    kind: String,
    caption: String,
    meal_label: Option<String>,
    kcal: Option<i32>,
    protein_g: Option<Decimal>,
    photo_data: Option<String>,
    visibility: String,
    likes_count: i64,
    liked_by_me: bool,
    comments_count: i64,
    created_at: DateTime<Utc>,
}

fn make_initials(name: &str) -> String {
    let parts: Vec<&str> = name.split_whitespace().collect();
    let mut out = String::with_capacity(2);
    for p in parts.iter().take(2) {
        if let Some(ch) = p.chars().next() {
            for up in ch.to_uppercase() {
                out.push(up);
            }
        }
    }
    if out.is_empty() {
        "GF".to_string()
    } else {
        out
    }
}

fn row_to_post_dto(r: PostRow, viewer_id: Uuid) -> CommunityPostDto {
    let initials = make_initials(&r.author_name);
    CommunityPostDto {
        id: r.id,
        author_id: r.user_id,
        author_name: r.author_name,
        author_initials: initials,
        kind: r.kind,
        caption: r.caption,
        meal_label: r.meal_label,
        kcal: r.kcal,
        protein_g: r.protein_g.and_then(|d| d.try_into().ok()),
        photo_data: r.photo_data,
        visibility: r.visibility,
        likes_count: r.likes_count,
        liked_by_me: r.liked_by_me,
        comments_count: r.comments_count,
        is_mine: r.user_id == viewer_id,
        created_at: r.created_at,
    }
}

pub async fn get_feed(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<FeedQuery>,
) -> AppResult<Json<Vec<CommunityPostDto>>> {
    let scope = query.scope.unwrap_or_else(|| "all".to_string()).to_lowercase();
    let limit = query.limit.unwrap_or(30).clamp(1, 60);

    let rows: Vec<PostRow> = match scope.as_str() {
        "mine" => {
            sqlx::query_as(
                r#"
                SELECT p.id, p.user_id, u.display_name AS author_name, p.kind, p.caption,
                       p.meal_label, p.kcal, p.protein_g, p.photo_data, p.visibility,
                       (SELECT COUNT(*) FROM community_likes l WHERE l.post_id = p.id) AS likes_count,
                       EXISTS(SELECT 1 FROM community_likes l WHERE l.post_id = p.id AND l.user_id = $1) AS liked_by_me,
                       (SELECT COUNT(*) FROM community_comments c WHERE c.post_id = p.id) AS comments_count,
                       p.created_at
                FROM community_posts p
                JOIN users u ON u.id = p.user_id
                WHERE p.user_id = $1 AND p.deleted_at IS NULL
                ORDER BY p.created_at DESC
                LIMIT $2
                "#,
            )
            .bind(auth.user_id)
            .bind(limit)
            .fetch_all(&state.pool)
            .await?
        }
        "following" => {
            sqlx::query_as(
                r#"
                SELECT p.id, p.user_id, u.display_name AS author_name, p.kind, p.caption,
                       p.meal_label, p.kcal, p.protein_g, p.photo_data, p.visibility,
                       (SELECT COUNT(*) FROM community_likes l WHERE l.post_id = p.id) AS likes_count,
                       EXISTS(SELECT 1 FROM community_likes l WHERE l.post_id = p.id AND l.user_id = $1) AS liked_by_me,
                       (SELECT COUNT(*) FROM community_comments c WHERE c.post_id = p.id) AS comments_count,
                       p.created_at
                FROM community_posts p
                JOIN users u ON u.id = p.user_id
                WHERE p.deleted_at IS NULL AND u.deleted_at IS NULL
                  AND (
                    p.user_id = $1
                    OR (
                      p.visibility IN ('public', 'followers')
                      AND EXISTS (SELECT 1 FROM community_follows f WHERE f.follower_id = $1 AND f.following_id = p.user_id)
                    )
                  )
                  AND NOT EXISTS (SELECT 1 FROM community_blocks b WHERE b.blocker_id = $1 AND b.blocked_id = p.user_id)
                ORDER BY p.created_at DESC
                LIMIT $2
                "#,
            )
            .bind(auth.user_id)
            .bind(limit)
            .fetch_all(&state.pool)
            .await?
        }
        _ => {
            sqlx::query_as(
                r#"
                SELECT p.id, p.user_id, u.display_name AS author_name, p.kind, p.caption,
                       p.meal_label, p.kcal, p.protein_g, p.photo_data, p.visibility,
                       (SELECT COUNT(*) FROM community_likes l WHERE l.post_id = p.id) AS likes_count,
                       EXISTS(SELECT 1 FROM community_likes l WHERE l.post_id = p.id AND l.user_id = $1) AS liked_by_me,
                       (SELECT COUNT(*) FROM community_comments c WHERE c.post_id = p.id) AS comments_count,
                       p.created_at
                FROM community_posts p
                JOIN users u ON u.id = p.user_id
                WHERE p.deleted_at IS NULL AND u.deleted_at IS NULL
                  AND (
                    p.user_id = $1
                    OR p.visibility = 'public'
                    OR (
                      p.visibility = 'followers'
                      AND EXISTS (SELECT 1 FROM community_follows f WHERE f.follower_id = $1 AND f.following_id = p.user_id)
                    )
                  )
                  AND NOT EXISTS (SELECT 1 FROM community_blocks b WHERE b.blocker_id = $1 AND b.blocked_id = p.user_id)
                ORDER BY p.created_at DESC
                LIMIT $2
                "#,
            )
            .bind(auth.user_id)
            .bind(limit)
            .fetch_all(&state.pool)
            .await?
        }
    };

    Ok(Json(
        rows.into_iter()
            .map(|r| row_to_post_dto(r, auth.user_id))
            .collect(),
    ))
}

pub async fn get_my_journal(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<JournalSummaryDto>> {
    let (posts_count,): (i64,) = sqlx::query_as(
        "SELECT COUNT(*) FROM community_posts WHERE user_id = $1 AND deleted_at IS NULL",
    )
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    let (followers_count,): (i64,) =
        sqlx::query_as("SELECT COUNT(*) FROM community_follows WHERE following_id = $1")
            .bind(auth.user_id)
            .fetch_one(&state.pool)
            .await?;

    let (following_count,): (i64,) =
        sqlx::query_as("SELECT COUNT(*) FROM community_follows WHERE follower_id = $1")
            .bind(auth.user_id)
            .fetch_one(&state.pool)
            .await?;

    let (current_w, target_w, social_privacy): (Decimal, Option<Decimal>, String) = sqlx::query_as(
        "SELECT current_weight_kg, target_weight_kg, social_privacy FROM user_profiles WHERE user_id = $1",
    )
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    let earliest_w: Option<(Decimal,)> = sqlx::query_as(
        "SELECT weight_kg FROM weight_logs WHERE user_id = $1 ORDER BY log_date ASC LIMIT 1",
    )
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    let current_weight_kg: f64 = current_w.try_into().unwrap_or(75.0);
    let initial_weight_kg: f64 = earliest_w
        .and_then(|(w,)| w.try_into().ok())
        .unwrap_or(current_weight_kg);

    let Json(posts) = get_feed(
        State(state),
        auth,
        Query(FeedQuery {
            scope: Some("mine".to_string()),
            limit: Some(30),
        }),
    )
    .await?;

    Ok(Json(JournalSummaryDto {
        posts_count,
        followers_count,
        following_count,
        social_privacy,
        initial_weight_kg,
        current_weight_kg,
        target_weight_kg: target_w.and_then(|d| d.try_into().ok()),
        posts,
    }))
}

#[derive(Debug, FromRow)]
struct AlbumPhotoRow {
    id: Uuid,
    meal_label: Option<String>,
    caption: String,
    kcal: Option<i32>,
    photo_data: String,
    created_at: DateTime<Utc>,
}

pub async fn get_album(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<AlbumPhotoDto>>> {
    let rows: Vec<AlbumPhotoRow> = sqlx::query_as(
        r#"
        SELECT id, meal_label, caption, kcal, photo_data, created_at
        FROM community_posts
        WHERE user_id = $1 AND deleted_at IS NULL AND photo_data IS NOT NULL
        ORDER BY created_at DESC
        LIMIT 60
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(
        rows.into_iter()
            .map(|r| AlbumPhotoDto {
                post_id: r.id,
                meal_label: r.meal_label,
                caption: r.caption,
                kcal: r.kcal,
                photo_data: r.photo_data,
                created_at: r.created_at,
            })
            .collect(),
    ))
}

pub async fn create_post(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<CreatePostInput>,
) -> AppResult<(StatusCode, Json<CommunityPostDto>)> {
    let caption = input.caption.trim().to_string();
    if caption.is_empty() || caption.chars().count() > 500 {
        return Err(AppError::validation(
            "Escreva uma legenda de até 500 caracteres.",
            Some("caption"),
        ));
    }

    let kind = input.kind.unwrap_or_else(|| "meal".to_string());
    if !matches!(kind.as_str(), "meal" | "weight" | "note") {
        return Err(AppError::validation("Tipo de publicação inválido.", Some("kind")));
    }

    let visibility = input.visibility.unwrap_or_else(|| "followers".to_string());
    if !matches!(visibility.as_str(), "private" | "followers" | "public") {
        return Err(AppError::validation(
            "Visibilidade inválida (use private, followers ou public).",
            Some("visibility"),
        ));
    }

    let photo_data = input.photo_data.filter(|s| !s.trim().is_empty());
    if let Some(ref data) = photo_data {
        let valid_prefix = data.starts_with("data:image/jpeg;base64,")
            || data.starts_with("data:image/webp;base64,")
            || data.starts_with("data:image/png;base64,");
        if !valid_prefix || data.len() > 350_000 {
            return Err(AppError::validation(
                "Foto inválida ou acima do limite (máximo 350 KB em JPEG, WebP ou PNG).",
                Some("photoData"),
            ));
        }
    }

    if let Some(kcal) = input.kcal {
        if !(0..=10000).contains(&kcal) {
            return Err(AppError::validation("Calorias fora do intervalo válido.", Some("kcal")));
        }
    }

    let meal_label = input
        .meal_label
        .map(|s| s.trim().chars().take(40).collect::<String>())
        .filter(|s| !s.is_empty());

    let post_id = input.id.unwrap_or_else(Uuid::now_v7);
    let protein_dec = input
        .protein_g
        .filter(|p| p.is_finite() && (0.0..=500.0).contains(p))
        .and_then(|p| Decimal::try_from(p).ok());

    let created_at: DateTime<Utc> = sqlx::query_scalar(
        r#"
        INSERT INTO community_posts (
            id, user_id, kind, caption, meal_label, kcal, protein_g, photo_data, visibility
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        RETURNING created_at
        "#,
    )
    .bind(post_id)
    .bind(auth.user_id)
    .bind(&kind)
    .bind(&caption)
    .bind(&meal_label)
    .bind(input.kcal)
    .bind(protein_dec)
    .bind(&photo_data)
    .bind(&visibility)
    .fetch_one(&state.pool)
    .await?;

    let (author_name,): (String,) =
        sqlx::query_as("SELECT display_name FROM users WHERE id = $1")
            .bind(auth.user_id)
            .fetch_one(&state.pool)
            .await?;

    let initials = make_initials(&author_name);
    Ok((
        StatusCode::CREATED,
        Json(CommunityPostDto {
            id: post_id,
            author_id: auth.user_id,
            author_name,
            author_initials: initials,
            kind,
            caption,
            meal_label,
            kcal: input.kcal,
            protein_g: input.protein_g,
            photo_data,
            visibility,
            likes_count: 0,
            liked_by_me: false,
            comments_count: 0,
            is_mine: true,
            created_at,
        }),
    ))
}

pub async fn delete_post(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(post_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    let res = sqlx::query(
        "UPDATE community_posts SET deleted_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL",
    )
    .bind(post_id)
    .bind(auth.user_id)
    .execute(&state.pool)
    .await?;

    if res.rows_affected() == 0 {
        return Err(AppError::not_found("POST_NOT_FOUND", "Publicação não encontrada."));
    }
    Ok(StatusCode::NO_CONTENT)
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ToggleLikeResp {
    pub post_id: Uuid,
    pub liked: bool,
    pub likes_count: i64,
}

pub async fn toggle_like(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(post_id): Path<Uuid>,
) -> AppResult<Json<ToggleLikeResp>> {
    let deleted = sqlx::query("DELETE FROM community_likes WHERE post_id = $1 AND user_id = $2")
        .bind(post_id)
        .bind(auth.user_id)
        .execute(&state.pool)
        .await?;

    let liked = if deleted.rows_affected() > 0 {
        false
    } else {
        sqlx::query(
            "INSERT INTO community_likes (post_id, user_id) VALUES ($1, $2) ON CONFLICT DO NOTHING",
        )
        .bind(post_id)
        .bind(auth.user_id)
        .execute(&state.pool)
        .await?;
        true
    };

    let (likes_count,): (i64,) =
        sqlx::query_as("SELECT COUNT(*) FROM community_likes WHERE post_id = $1")
            .bind(post_id)
            .fetch_one(&state.pool)
            .await?;

    Ok(Json(ToggleLikeResp {
        post_id,
        liked,
        likes_count,
    }))
}

pub async fn list_comments(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(post_id): Path<Uuid>,
) -> AppResult<Json<Vec<CommunityCommentDto>>> {
    let rows: Vec<(Uuid, Uuid, String, String, DateTime<Utc>)> = sqlx::query_as(
        r#"
        SELECT c.id, c.user_id, u.display_name, c.body, c.created_at
        FROM community_comments c
        JOIN users u ON u.id = c.user_id
        WHERE c.post_id = $1
          AND NOT EXISTS (SELECT 1 FROM community_blocks b WHERE b.blocker_id = $2 AND b.blocked_id = c.user_id)
        ORDER BY c.created_at ASC
        LIMIT 100
        "#,
    )
    .bind(post_id)
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(
        rows.into_iter()
            .map(|(id, author_id, author_name, body, created_at)| CommunityCommentDto {
                id,
                author_id,
                author_name,
                body,
                created_at,
            })
            .collect(),
    ))
}

pub async fn add_comment(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(post_id): Path<Uuid>,
    Json(input): Json<CreateCommentInput>,
) -> AppResult<(StatusCode, Json<CommunityCommentDto>)> {
    let body = input.body.trim().to_string();
    if body.is_empty() || body.chars().count() > 300 {
        return Err(AppError::validation(
            "Comentário deve ter entre 1 e 300 caracteres.",
            Some("body"),
        ));
    }

    let id = Uuid::now_v7();
    let created_at: DateTime<Utc> = sqlx::query_scalar(
        "INSERT INTO community_comments (id, post_id, user_id, body) VALUES ($1, $2, $3, $4) RETURNING created_at",
    )
    .bind(id)
    .bind(post_id)
    .bind(auth.user_id)
    .bind(&body)
    .fetch_one(&state.pool)
    .await?;

    let (author_name,): (String,) =
        sqlx::query_as("SELECT display_name FROM users WHERE id = $1")
            .bind(auth.user_id)
            .fetch_one(&state.pool)
            .await?;

    Ok((
        StatusCode::CREATED,
        Json(CommunityCommentDto {
            id,
            author_id: auth.user_id,
            author_name,
            body,
            created_at,
        }),
    ))
}

pub async fn report_post(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(post_id): Path<Uuid>,
    Json(input): Json<ReportPostInput>,
) -> AppResult<StatusCode> {
    let reason = input.reason.trim();
    if reason.is_empty() || reason.chars().count() > 300 {
        return Err(AppError::validation(
            "Descreva brevemente o motivo da denúncia.",
            Some("reason"),
        ));
    }
    sqlx::query(
        "INSERT INTO community_reports (id, post_id, reporter_id, reason) VALUES ($1, $2, $3, $4)",
    )
    .bind(Uuid::now_v7())
    .bind(post_id)
    .bind(auth.user_id)
    .bind(reason)
    .execute(&state.pool)
    .await?;
    Ok(StatusCode::CREATED)
}

pub async fn search_people(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<PeopleQuery>,
) -> AppResult<Json<Vec<PersonDto>>> {
    let q = query.q.unwrap_or_default().trim().to_string();
    let rows: Vec<(Uuid, String, Option<String>, String, bool, i64)> = sqlx::query_as(
        r#"
        SELECT u.id, u.display_name, p.bio, p.goal_type,
               EXISTS(SELECT 1 FROM community_follows f WHERE f.follower_id = $1 AND f.following_id = u.id) AS is_following,
               (SELECT COUNT(*) FROM community_posts cp WHERE cp.user_id = u.id AND cp.deleted_at IS NULL AND cp.visibility <> 'private') AS posts_count
        FROM users u
        JOIN user_profiles p ON p.user_id = u.id
        WHERE u.id <> $1 AND u.deleted_at IS NULL
          AND p.social_privacy <> 'private'
          AND NOT EXISTS (SELECT 1 FROM community_blocks b WHERE b.blocker_id = $1 AND b.blocked_id = u.id)
          AND ($2 = '' OR unaccent(u.display_name) ILIKE '%' || unaccent($2) || '%')
        ORDER BY posts_count DESC, u.display_name ASC
        LIMIT 30
        "#,
    )
    .bind(auth.user_id)
    .bind(&q)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(
        rows.into_iter()
            .map(|(id, display_name, bio, goal_type, is_following, posts_count)| {
                let initials = make_initials(&display_name);
                PersonDto {
                    id,
                    display_name,
                    initials,
                    bio,
                    goal_type,
                    is_following,
                    posts_count,
                }
            })
            .collect(),
    ))
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ToggleFollowResp {
    pub user_id: Uuid,
    pub following: bool,
}

pub async fn toggle_follow(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(target_id): Path<Uuid>,
) -> AppResult<Json<ToggleFollowResp>> {
    if target_id == auth.user_id {
        return Err(AppError::validation("Você não pode seguir a si mesmo.", None));
    }

    let deleted = sqlx::query(
        "DELETE FROM community_follows WHERE follower_id = $1 AND following_id = $2",
    )
    .bind(auth.user_id)
    .bind(target_id)
    .execute(&state.pool)
    .await?;

    let following = if deleted.rows_affected() > 0 {
        false
    } else {
        sqlx::query(
            "INSERT INTO community_follows (follower_id, following_id) VALUES ($1, $2) ON CONFLICT DO NOTHING",
        )
        .bind(auth.user_id)
        .bind(target_id)
        .execute(&state.pool)
        .await?;
        true
    };

    Ok(Json(ToggleFollowResp {
        user_id: target_id,
        following,
    }))
}

pub async fn block_user(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(target_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    if target_id == auth.user_id {
        return Err(AppError::validation("Não é possível bloquear a própria conta.", None));
    }
    sqlx::query(
        "INSERT INTO community_blocks (blocker_id, blocked_id) VALUES ($1, $2) ON CONFLICT DO NOTHING",
    )
    .bind(auth.user_id)
    .bind(target_id)
    .execute(&state.pool)
    .await?;
    let _ = sqlx::query(
        "DELETE FROM community_follows WHERE (follower_id = $1 AND following_id = $2) OR (follower_id = $2 AND following_id = $1)",
    )
    .bind(auth.user_id)
    .bind(target_id)
    .execute(&state.pool)
    .await;
    Ok(StatusCode::NO_CONTENT)
}
