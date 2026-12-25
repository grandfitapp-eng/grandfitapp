<script lang="ts">
  import { untrack } from 'svelte';
  import { api } from '../api/client';
  import AccountInvite from '../components/AccountInvite.svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import type { AlbumPhoto, CommunityComment, CommunityPost, SocialPrivacy } from '../types';
  import { fmtDec, fmtInt } from '../utils/format';

  type CommTab = 'feed' | 'journal' | 'album';
  let activeTab = $state<CommTab>('feed');
  let feedScope = $state<'all' | 'following'>('all');

  // Composer sheet state
  let showComposer = $state(false);
  let postKind = $state<'meal' | 'weight' | 'note'>('meal');
  let caption = $state('');
  let mealLabel = $state('Almoço');
  let kcalInput = $state<string>('');
  let proteinInput = $state<string>('');
  let visibility = $state<SocialPrivacy>('followers');
  let photoData = $state<string | null>(null);
  let compressingPhoto = $state(false);
  let savingPost = $state(false);

  // People search sheet state
  let showPeople = $state(false);
  let peopleQuery = $state('');

  // Comments & moderation sheet state
  let commentsPost = $state<CommunityPost | null>(null);
  let commentsList = $state<CommunityComment[]>([]);
  let newComment = $state('');
  let menuPost = $state<CommunityPost | null>(null);
  let previewPhoto = $state<AlbumPhoto | null>(null);

  const tabOptions = [
    { value: 'feed', label: 'Feed' },
    { value: 'journal', label: 'Meu Jornal' },
    { value: 'album', label: 'Álbum' }
  ] as const;

  const privacyOptions = [
    { value: 'private', label: 'Privado' },
    { value: 'followers', label: 'Seguidores' },
    { value: 'public', label: 'Público' }
  ] as const;

  // Carrega ao abrir a aba e de novo quando a conta entra com a tela aberta.
  $effect(() => {
    if (!app.hasAccount) return;
    void app.user?.id;
    untrack(() => void app.loadCommunityData(feedScope));
  });

  function relativeDate(iso: string): string {
    const dt = new Date(iso);
    const diffMin = Math.max(0, Math.round((Date.now() - dt.getTime()) / 60000));
    if (diffMin < 1) return 'agora';
    if (diffMin < 60) return `há ${diffMin} min`;
    const diffH = Math.round(diffMin / 60);
    if (diffH < 24) return `há ${diffH} h`;
    return dt.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short' });
  }

  function visibilityLabel(v: string): string {
    if (v === 'public') return 'Público';
    if (v === 'followers') return 'Seguidores';
    return 'Privado';
  }

  /** Compress selected image client-side via canvas (< 160 KB JPEG) for fast mobile uploads */
  async function handlePhotoSelected(e: Event) {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    compressingPhoto = true;
    try {
      const dataUrl = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result));
        reader.onerror = () => reject(new Error('Falha ao ler imagem'));
        reader.readAsDataURL(file);
      });

      const img = await new Promise<HTMLImageElement>((resolve, reject) => {
        const el = new Image();
        el.onload = () => resolve(el);
        el.onerror = () => reject(new Error('Imagem inválida'));
        el.src = dataUrl;
      });

      const maxDim = 900;
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height, 1));
      const w = Math.max(1, Math.round(img.width * scale));
      const h = Math.max(1, Math.round(img.height * scale));
      const canvas = document.createElement('canvas');
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d');
      if (!ctx) throw new Error('Canvas indisponível');
      ctx.drawImage(img, 0, 0, w, h);

      let out = canvas.toDataURL('image/jpeg', 0.78);
      if (out.length > 320_000) out = canvas.toDataURL('image/jpeg', 0.6);
      photoData = out;
    } catch {
      app.showToast('Não foi possível processar a imagem.', { durationMs: 2800 });
    } finally {
      compressingPhoto = false;
    }
  }

  async function publishPost() {
    if (!caption.trim() || savingPost) return;
    savingPost = true;
    try {
      const kcal = kcalInput.trim() ? Number(kcalInput) : null;
      const prot = proteinInput.trim() ? Number(proteinInput) : null;
      await app.createCommunityPost({
        kind: postKind,
        caption: caption.trim(),
        mealLabel: postKind === 'meal' ? mealLabel : null,
        kcal: kcal !== null && Number.isFinite(kcal) ? Math.min(10000, Math.max(0, Math.round(kcal))) : null,
        proteinG: prot !== null && Number.isFinite(prot) ? Math.round(prot * 10) / 10 : null,
        photoData,
        visibility
      });
      caption = '';
      kcalInput = '';
      proteinInput = '';
      photoData = null;
      showComposer = false;
    } finally {
      savingPost = false;
    }
  }

  async function openComments(post: CommunityPost) {
    commentsPost = post;
    commentsList = [];
    newComment = '';
    if (app.user && app.isOnline) {
      try {
        commentsList = await api.listPostComments(post.id);
      } catch {
        // ignore
      }
    }
  }

  async function sendComment() {
    const post = commentsPost;
    const body = newComment.trim();
    if (!post || !body || app.needsConnection()) return;
    newComment = '';
    let added: CommunityComment = {
      id: String(Date.now()),
      authorId: 'local',
      authorName: app.profile.displayName || 'Você',
      body,
      createdAt: new Date().toISOString()
    };
    if (app.user) {
      try {
        added = await api.addPostComment(post.id, body);
      } catch {
        newComment = body;
        app.showToast('Não foi possível enviar o comentário. Tente de novo.', { durationMs: 3200 });
        return;
      }
    }
    commentsList = [...commentsList, added];
    app.communityFeed = app.communityFeed.map((p) =>
      p.id === post.id ? { ...p, commentsCount: p.commentsCount + 1 } : p
    );
  }

  async function changePrivacy(next: SocialPrivacy) {
    await app.updateProfile({ socialPrivacy: next });
    if (app.journalSummary) {
      app.journalSummary = { ...app.journalSummary, socialPrivacy: next };
    }
    app.showToast(`Privacidade definida para ${visibilityLabel(next)}`, { durationMs: 2400 });
  }

  const journal = $derived(app.journalSummary);
  const weightJourneyPct = $derived.by(() => {
    if (!journal || journal.targetWeightKg === null) return 0;
    const total = Math.abs(journal.initialWeightKg - journal.targetWeightKg);
    if (total < 0.1) return 100;
    return Math.min(
      100,
      Math.max(0, Math.round((Math.abs(journal.initialWeightKg - journal.currentWeightKg) / total) * 100))
    );
  });
</script>

<!-- 09 · Comunidade, Meu Jornal & Álbum de Refeições (Bloco E) -->
<section aria-label="Comunidade, jornal e álbum de refeições" class="space-y-4 pb-8">
  <header class="flex items-center justify-between gap-2 pt-1">
    <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">Comunidade</h1>
    {#if app.hasAccount}
    <div class="flex items-center gap-2 shrink-0">
      <button
        type="button"
        onclick={() => {
          showPeople = true;
          void app.searchCommunityPeople('');
        }}
        aria-label="Encontrar pessoas"
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full border"
        style:background="var(--bg-surface)"
        style:color="var(--ink-primary)"
        style:border-color="var(--line-hairline)"
      >
        <Icon name="magnifying-glass-duotone" size={19} />
      </button>
      <button
        type="button"
        onclick={() => (showComposer = true)}
        aria-label="Nova publicação ou foto de refeição"
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full"
        style:background="var(--accent)"
        style:color="var(--on-accent)"
      >
        <Icon name="camera-duotone" size={19} />
      </button>
    </div>
    {/if}
  </header>

  {#if !app.hasAccount}
    <AccountInvite
      icon="users-three-duotone"
      title="Crie sua conta para participar"
      text="Guarde fotos das refeições, escreva seu jornal e acompanhe outras pessoas. Nada é publicado sem você escolher."
    />
  {:else}
  <SegmentedControl
    options={tabOptions}
    value={activeTab}
    onChange={(v) => (activeTab = v)}
    ariaLabel="Seções da comunidade"
  />

  <!-- Watermelon `journal-navigation` editorial section crossfade -->
  {#key activeTab}
    <div class="motion-reveal-y space-y-4">
  {#if activeTab === 'feed'}
    <!-- Feed Scope Switch -->
    {#if app.user}
      <div class="flex items-center gap-2">
        {#each [
          { id: 'all', label: 'Explorar' },
          { id: 'following', label: 'Seguindo' }
        ] as sc (sc.id)}
          <button
            type="button"
            onclick={() => {
              feedScope = sc.id as 'all' | 'following';
              void app.loadCommunityData(feedScope);
            }}
            class="pressable min-h-[36px] px-3.5 rounded-full text-[13px] font-semibold"
            style:background={feedScope === sc.id ? 'var(--ink-primary)' : 'var(--bg-surface)'}
            style:color={feedScope === sc.id ? 'var(--bg-surface)' : 'var(--ink-secondary)'}
            style:border={feedScope === sc.id ? '1px solid transparent' : '1px solid var(--line-hairline)'}
          >
            {sc.label}
          </button>
        {/each}
      </div>
    {/if}

    <!-- Privacy notice -->
    <div
      class="flex items-center gap-2.5 px-3.5 py-2.5 rounded-[14px] text-[12.5px] font-medium"
      style:background="var(--accent-soft)"
      style:color="var(--accent)"
    >
      <Icon name="shield-check-duotone" size={17} />
      <span>Seu diário é privado por padrão. Você escolhe o que publicar.</span>
    </div>

    {#if app.communityFeed.length === 0}
      <div class="ios-group p-6 text-center space-y-2.5">
        <p class="text-[15.5px] font-semibold">Nenhuma publicação ainda</p>
        <p class="text-[13.5px]" style:color="var(--ink-secondary)">
          Compartilhe uma refeição, marco de peso ou salve fotos privadas no seu álbum.
        </p>
        <button
          type="button"
          onclick={() => (showComposer = true)}
          class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
          style:background="var(--accent)"
          style:color="var(--on-accent)"
        >
          <Icon name="camera-duotone" size={16} />
          <span>Publicar agora</span>
        </button>
      </div>
    {:else}
      <div class="space-y-3">
        {#each app.communityFeed as post, pIdx (post.id)}
          <article class="ios-group motion-item-in overflow-hidden" style:--stagger-i={pIdx}>
            <div class="flex items-center justify-between gap-2 px-4 pt-3.5 pb-2.5">
              <div class="flex items-center gap-2.5 min-w-0">
                <span
                  class="flex items-center justify-center w-9 h-9 rounded-full text-[12.5px] font-bold shrink-0"
                  style:background="var(--accent-soft)"
                  style:color="var(--accent)"
                >
                  {post.authorInitials}
                </span>
                <div class="min-w-0">
                  <span class="block text-[14px] font-semibold wrap-break-word">{post.authorName}</span>
                  <span class="block text-[11.5px]" style:color="var(--ink-secondary)">
                    {relativeDate(post.createdAt)}{post.mealLabel ? ` · ${post.mealLabel}` : ''} · {visibilityLabel(post.visibility)}
                  </span>
                </div>
              </div>
              <button
                type="button"
                onclick={() => (menuPost = post)}
                aria-label="Opções da publicação"
                class="pressable flex items-center justify-center w-10 h-10 rounded-full shrink-0"
                style:color="var(--ink-tertiary)"
              >
                <Icon name="dots-three-bold" size={18} />
              </button>
            </div>

            {#if post.photoData}
              <div class="px-3.5 pb-2.5">
                <div class="relative rounded-[16px] overflow-hidden border" style:border-color="var(--line-hairline)">
                  <img
                    src={post.photoData}
                    alt={post.caption}
                    class="w-full max-h-[260px] object-cover block"
                    loading="lazy"
                  />
                  {#if post.kcal !== null || post.proteinG !== null}
                    <div
                      class="absolute inset-x-0 bottom-0 px-3 py-2 flex items-center justify-between text-[12px] font-semibold tnum text-white"
                      style="background: linear-gradient(180deg, transparent 0%, rgba(10,14,24,0.78) 100%);"
                    >
                      <span>{post.mealLabel ?? 'Refeição'}</span>
                      <span>
                        {post.kcal !== null ? `${fmtInt(post.kcal)} kcal` : ''}
                        {post.proteinG !== null ? ` · ${Math.round(post.proteinG)} g P` : ''}
                      </span>
                    </div>
                  {/if}
                </div>
              </div>
            {/if}

            <p class="px-4 pb-2.5 text-[14.5px] leading-snug">{post.caption}</p>

            <div class="flex items-center gap-4 px-4 py-2.5 border-t tnum">
              <button
                type="button"
                onclick={() => app.togglePostLike(post)}
                class="pressable inline-flex items-center gap-1.5 min-h-[36px] text-[13px] font-semibold transition-colors"
                style:color={post.likedByMe ? 'var(--accent)' : 'var(--ink-secondary)'}
              >
                {#key post.likedByMe}
                  <span class="save-pop inline-flex">
                    <Icon name={post.likedByMe ? 'heart-fill' : 'heart-duotone'} size={18} />
                  </span>
                {/key}
                <span>{post.likesCount}</span>
              </button>
              <button
                type="button"
                onclick={() => openComments(post)}
                class="pressable inline-flex items-center gap-1.5 min-h-[36px] text-[13px] font-semibold"
                style:color="var(--ink-secondary)"
              >
                <Icon name="chat-circle-duotone" size={18} />
                <span>{post.commentsCount}</span>
              </button>
            </div>
          </article>
        {/each}
      </div>
    {/if}
  {:else if activeTab === 'journal'}
    <!-- Meu Jornal -->
    {#if journal}
      <div class="ios-group p-4 space-y-3.5 tnum">
        <div class="grid grid-cols-3 gap-2 text-center">
          <div class="rounded-[12px] py-2" style:background="var(--bg-well)">
            <span class="block text-[11px]" style:color="var(--ink-secondary)">Publicações</span>
            <span class="text-[17px] font-bold">{journal.postsCount}</span>
          </div>
          <div class="rounded-[12px] py-2" style:background="var(--bg-well)">
            <span class="block text-[11px]" style:color="var(--ink-secondary)">Seguidores</span>
            <span class="text-[17px] font-bold">{journal.followersCount}</span>
          </div>
          <div class="rounded-[12px] py-2" style:background="var(--bg-well)">
            <span class="block text-[11px]" style:color="var(--ink-secondary)">Seguindo</span>
            <span class="text-[17px] font-bold">{journal.followingCount}</span>
          </div>
        </div>

        <div class="space-y-1.5">
          <div class="flex justify-between text-[12.5px]" style:color="var(--ink-secondary)">
            <span>Inicial: {fmtDec(journal.initialWeightKg, 1)} kg</span>
            <strong style:color="var(--accent)">Atual: {fmtDec(journal.currentWeightKg, 1)} kg</strong>
            <span>{journal.targetWeightKg ? `Meta: ${fmtDec(journal.targetWeightKg, 1)} kg` : ''}</span>
          </div>
          <div class="h-1.5 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
            <div
              class="motion-bar-x h-full w-full rounded-full"
              style:transform="scaleX({weightJourneyPct / 100})"
              style:background="var(--accent)"
            ></div>
          </div>
        </div>

        <div class="space-y-1.5 pt-1 border-t">
          <span class="block text-[12.5px] font-semibold" style:color="var(--ink-secondary)">
            Quem pode ver seu perfil social
          </span>
          <SegmentedControl
            options={privacyOptions}
            value={(journal.socialPrivacy as SocialPrivacy) || 'private'}
            onChange={changePrivacy}
            ariaLabel="Privacidade do perfil social"
          />
        </div>
      </div>

      <div class="space-y-2.5">
        <div class="flex items-center justify-between px-1">
          <h2 class="text-[15.5px] font-semibold">Suas publicações</h2>
          <button
            type="button"
            onclick={() => (showComposer = true)}
            class="pressable text-[13px] font-semibold"
            style:color="var(--accent)"
          >
            + Nova nota
          </button>
        </div>

        {#if journal.posts.length === 0}
          <div class="ios-group p-5 text-center text-[13.5px]" style:color="var(--ink-secondary)">
            Registre notas de evolução ou fotos de refeições para montar sua linha do tempo.
          </div>
        {:else}
          {#each journal.posts as post (post.id)}
            <article class="ios-group p-4 space-y-2">
              <div class="flex items-center justify-between text-[12px]" style:color="var(--ink-secondary)">
                <span>{relativeDate(post.createdAt)} · {visibilityLabel(post.visibility)}</span>
                <button
                  type="button"
                  onclick={() => app.deleteCommunityPost(post.id)}
                  aria-label="Excluir publicação"
                  style:color="var(--ink-tertiary)"
                >
                  <Icon name="trash-duotone" size={16} />
                </button>
              </div>
              <p class="text-[14.5px]">{post.caption}</p>
            </article>
          {/each}
        {/if}
      </div>
    {/if}
  {:else}
    <!-- Álbum de Fotos de Refeições -->
    <div class="flex items-center justify-between px-1">
      <h2 class="text-[15.5px] font-semibold">Álbum de refeições</h2>
      <button
        type="button"
        onclick={() => {
          postKind = 'meal';
          showComposer = true;
        }}
        class="pressable inline-flex items-center gap-1.5 text-[13.5px] font-semibold"
        style:color="var(--accent)"
      >
        <Icon name="camera-duotone" size={16} />
        <span>Adicionar foto</span>
      </button>
    </div>

    {#if app.mealAlbum.length === 0}
      <div class="ios-group p-6 text-center space-y-2.5">
        <p class="text-[15px] font-semibold">Seu álbum está vazio</p>
        <p class="text-[13.5px]" style:color="var(--ink-secondary)">
          Fotografe suas refeições (mesmo em modo privado) para manter um diário visual leve.
        </p>
        <button
          type="button"
          onclick={() => {
            postKind = 'meal';
            visibility = 'private';
            showComposer = true;
          }}
          class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
          style:background="var(--accent)"
          style:color="var(--on-accent)"
        >
          <Icon name="camera-duotone" size={16} />
          <span>Registrar primeira foto</span>
        </button>
      </div>
    {:else}
      <div class="grid grid-cols-3 gap-2">
        {#each app.mealAlbum as photo, aIdx (photo.postId)}
          <button
            type="button"
            onclick={() => (previewPhoto = photo)}
            class="motion-item-in pressable relative aspect-square rounded-[14px] overflow-hidden border"
            style:--stagger-i={aIdx}
            style:border-color="var(--line-hairline)"
          >
            <img
              src={photo.photoData}
              alt={photo.caption}
              class="w-full h-full object-cover outline-1 -outline-offset-1 outline-black/10 dark:outline-white/10"
              loading="lazy"
            />
            {#if photo.kcal !== null}
              <span
                class="tnum absolute left-1.5 bottom-1.5 px-1.5 py-0.5 rounded-[7px] text-[10.5px] font-bold text-white"
                style="background: rgba(10,14,24,0.72);"
              >
                {fmtInt(photo.kcal)} kcal
              </span>
            {/if}
          </button>
        {/each}
      </div>
    {/if}
  {/if}
    </div>
  {/key}
  {/if}
</section>

<!-- Composer Sheet -->
<GlassModalSheet
  open={showComposer}
  title="Nova publicação"
  subtitle="Salve no álbum privado ou compartilhe na comunidade"
  onClose={() => (showComposer = false)}
>
  <div class="space-y-3.5">
    <div class="grid grid-cols-3 gap-1.5">
      {#each [
        { id: 'meal', label: 'Refeição' },
        { id: 'weight', label: 'Evolução' },
        { id: 'note', label: 'Nota' }
      ] as k (k.id)}
        <button
          type="button"
          onclick={() => (postKind = k.id as 'meal' | 'weight' | 'note')}
          class="pressable min-h-[38px] rounded-[11px] text-[13px] font-semibold"
          style:background={postKind === k.id ? 'var(--accent-soft)' : 'var(--bg-well)'}
          style:color={postKind === k.id ? 'var(--accent)' : 'var(--ink-secondary)'}
        >
          {k.label}
        </button>
      {/each}
    </div>

    <label
      class="pressable flex items-center justify-center gap-2 w-full min-h-[48px] rounded-[14px] border border-dashed text-[14px] font-semibold cursor-pointer"
      style:border-color="var(--accent)"
      style:color="var(--accent)"
      style:background="var(--accent-soft)"
    >
      <Icon name="camera-duotone" size={19} />
      <span>{compressingPhoto ? 'Otimizando foto...' : photoData ? 'Trocar foto' : 'Escolher ou tirar foto'}</span>
      <input type="file" accept="image/*" capture="environment" class="sr-only" onchange={handlePhotoSelected} />
    </label>

    {#if photoData}
      <div class="relative rounded-[14px] overflow-hidden">
        <img src={photoData} alt="Prévia da foto selecionada" class="w-full max-h-[180px] object-cover" />
        <button
          type="button"
          onclick={() => (photoData = null)}
          aria-label="Remover foto"
          class="pressable absolute top-2 right-2 w-8 h-8 rounded-full flex items-center justify-center text-white"
          style="background: rgba(0,0,0,0.65);"
        >
          <Icon name="x-bold" size={12} />
        </button>
      </div>
    {/if}

    {#if postKind === 'meal'}
      <div class="grid grid-cols-2 gap-2">
        <select
          bind:value={mealLabel}
          aria-label="Refeição"
          class="col-span-2 h-[44px] px-2.5 rounded-[12px] border text-[13.5px] font-medium"
          style:background="var(--bg-surface)"
        >
          <option value="Café da manhã">Café da manhã</option>
          <option value="Almoço">Almoço</option>
          <option value="Lanches">Lanches</option>
          <option value="Jantar">Jantar</option>
        </select>
        <input
          type="number"
          inputmode="numeric"
          bind:value={kcalInput}
          placeholder="kcal"
          aria-label="Calorias da refeição"
          class="tnum h-[44px] px-3 rounded-[12px] border text-[14px]"
          style:background="var(--bg-surface)"
        />
        <input
          type="number"
          inputmode="decimal"
          bind:value={proteinInput}
          placeholder="Proteína (g)"
          aria-label="Proteína em gramas"
          class="tnum h-[44px] px-3 rounded-[12px] border text-[14px]"
          style:background="var(--bg-surface)"
        />
      </div>
    {/if}

    <textarea
      bind:value={caption}
      rows="3"
      maxlength="500"
      placeholder="Escreva uma legenda curta sobre sua refeição ou progresso..."
      aria-label="Legenda da publicação"
      class="w-full p-3.5 rounded-[14px] border text-[15px] resize-none"
      style:background="var(--bg-surface)"
    ></textarea>

    <div class="space-y-1.5">
      <span class="block text-[12px] font-semibold" style:color="var(--ink-secondary)">Visibilidade</span>
      <SegmentedControl
        options={privacyOptions}
        value={visibility}
        onChange={(v) => (visibility = v)}
        ariaLabel="Visibilidade da publicação"
      />
    </div>
  </div>

  {#snippet footer()}
    <button
      type="button"
      onclick={publishPost}
      disabled={!caption.trim() || savingPost}
      class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-45"
      style:background="var(--accent)"
      style:color="var(--on-accent)"
    >
      {savingPost ? 'Publicando...' : 'Publicar'}
    </button>
  {/snippet}
</GlassModalSheet>

<!-- People Search Sheet -->
<GlassModalSheet
  open={showPeople}
  title="Encontrar pessoas"
  subtitle="Somente perfis com visibilidade pública ou seguidores"
  onClose={() => (showPeople = false)}
>
  <div class="space-y-3">
    <input
      type="search"
      bind:value={peopleQuery}
      oninput={() => app.searchCommunityPeople(peopleQuery)}
      placeholder="Buscar por nome..."
      aria-label="Buscar pessoas"
      class="w-full h-[46px] px-4 rounded-[14px] border text-[15px]"
      style:background="var(--bg-surface)"
    />

    {#if !app.user}
      <p class="text-[13.5px] text-center py-4" style:color="var(--ink-secondary)">
        Entre ou crie sua conta no Perfil para encontrar e seguir outras pessoas.
      </p>
    {:else if app.peopleResults.length === 0}
      <p class="text-[13.5px] text-center py-4" style:color="var(--ink-secondary)">
        Nenhuma pessoa encontrada com esse nome.
      </p>
    {:else}
      <div class="ios-group overflow-hidden divide-y">
        {#each app.peopleResults as person (person.id)}
          <div class="flex items-center justify-between gap-3 px-4 py-3">
            <div class="flex items-center gap-2.5 min-w-0">
              <span
                class="flex items-center justify-center w-9 h-9 rounded-full text-[12.5px] font-bold shrink-0"
                style:background="var(--accent-soft)"
                style:color="var(--accent)"
              >
                {person.initials}
              </span>
              <div class="min-w-0">
                <span class="block text-[14.5px] font-semibold wrap-break-word">{person.displayName}</span>
                <span class="block text-[12px] wrap-break-word" style:color="var(--ink-secondary)">
                  {person.bio ?? `${person.postsCount} ${person.postsCount === 1 ? 'publicação' : 'publicações'}`}
                </span>
              </div>
            </div>
            <button
              type="button"
              onclick={() => app.toggleFollow(person)}
              class="pressable min-h-[36px] px-3.5 rounded-full text-[13px] font-semibold shrink-0"
              style:background={person.isFollowing ? 'var(--bg-well)' : 'var(--accent)'}
              style:color={person.isFollowing ? 'var(--ink-primary)' : 'var(--on-accent)'}
            >
              {person.isFollowing ? 'Seguindo' : 'Seguir'}
            </button>
          </div>
        {/each}
      </div>
    {/if}
  </div>
</GlassModalSheet>

<!-- Comments Sheet -->
<GlassModalSheet
  open={commentsPost !== null}
  title="Comentários"
  subtitle={commentsPost?.authorName}
  onClose={() => (commentsPost = null)}
>
  <div class="space-y-3">
    {#if commentsList.length === 0}
      <p class="text-[13.5px] py-3 text-center" style:color="var(--ink-secondary)">
        Seja o primeiro a comentar.
      </p>
    {:else}
      <div class="space-y-2.5">
        {#each commentsList as c (c.id)}
          <div class="rounded-[13px] px-3.5 py-2.5" style:background="var(--bg-well)">
            <div class="flex items-baseline justify-between gap-2">
              <span class="text-[13px] font-semibold">{c.authorName}</span>
              <span class="text-[11px]" style:color="var(--ink-tertiary)">{relativeDate(c.createdAt)}</span>
            </div>
            <p class="text-[13.5px] mt-0.5">{c.body}</p>
          </div>
        {/each}
      </div>
    {/if}

    <div class="flex items-center gap-2 pt-2">
      <input
        type="text"
        bind:value={newComment}
        maxlength="300"
        placeholder="Escrever comentário..."
        aria-label="Novo comentário"
        class="flex-1 h-[44px] px-3.5 rounded-[12px] border text-[15px]"
        style:background="var(--bg-surface)"
      />
      <button
        type="button"
        onclick={sendComment}
        disabled={!newComment.trim()}
        class="pressable h-[44px] px-4 rounded-[12px] text-[13.5px] font-semibold disabled:opacity-45"
        style:background="var(--accent)"
        style:color="var(--on-accent)"
      >
        Enviar
      </button>
    </div>
  </div>
</GlassModalSheet>

<!-- Moderation / Post Options Sheet -->
<GlassModalSheet
  open={menuPost !== null}
  title="Opções da publicação"
  onClose={() => (menuPost = null)}
>
  {#if menuPost}
    <div class="space-y-2">
      {#if menuPost.isMine}
        <button
          type="button"
          onclick={() => {
            const id = menuPost!.id;
            menuPost = null;
            void app.deleteCommunityPost(id);
          }}
          class="pressable w-full min-h-[48px] rounded-[14px] text-[14.5px] font-semibold"
          style:background="var(--signal-over-soft)"
          style:color="var(--signal-over)"
        >
          Excluir publicação
        </button>
      {:else}
        <button
          type="button"
          onclick={() => {
            const p = menuPost!;
            menuPost = null;
            void app.reportAndHidePost(p, 'Conteúdo inadequado reportado pelo usuário');
          }}
          class="pressable w-full min-h-[48px] rounded-[14px] text-[14.5px] font-semibold"
          style:background="var(--bg-well)"
          style:color="var(--ink-primary)"
        >
          Denunciar publicação
        </button>
        <button
          type="button"
          onclick={() => {
            const authorId = menuPost!.authorId;
            menuPost = null;
            void app.blockAuthor(authorId);
          }}
          class="pressable w-full min-h-[48px] rounded-[14px] text-[14.5px] font-semibold"
          style:background="var(--signal-over-soft)"
          style:color="var(--signal-over)"
        >
          Bloquear usuário
        </button>
      {/if}
    </div>
  {/if}
</GlassModalSheet>

<!-- Album Full Photo Preview Sheet -->
<GlassModalSheet
  open={previewPhoto !== null}
  title={previewPhoto?.mealLabel ?? 'Foto do álbum'}
  subtitle={previewPhoto ? relativeDate(previewPhoto.createdAt) : undefined}
  onClose={() => (previewPhoto = null)}
>
  {#if previewPhoto}
    <div class="space-y-3">
      <img src={previewPhoto.photoData} alt={previewPhoto.caption} class="w-full rounded-[16px] object-cover max-h-[380px]" />
      <p class="text-[14.5px]">{previewPhoto.caption}</p>
      {#if previewPhoto.kcal !== null}
        <p class="tnum text-[13px] font-semibold" style:color="var(--accent)">
          {fmtInt(previewPhoto.kcal)} kcal registradas
        </p>
      {/if}
    </div>
  {/if}
</GlassModalSheet>
