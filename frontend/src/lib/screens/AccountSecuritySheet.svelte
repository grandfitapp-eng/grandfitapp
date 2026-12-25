<script lang="ts">
  import { api, ApiError } from '../api/client';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import OtpCodeInput from '../components/OtpCodeInput.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';

  type SecurityTab = 'email' | 'password' | 'sessions';
  let tab = $state<SecurityTab>('email');

  // Verify email state
  let verifyCode = $state('');
  let cooldown = $state(0);

  // Change email state
  let newEmail = $state('');
  let emailCurrentPassword = $state('');
  let emailChangeCode = $state('');
  let awaitingNewEmailCode = $state(false);

  // Change password state
  let currentPassword = $state('');
  let newPassword = $state('');

  let loading = $state(false);
  let errorMsg = $state('');
  let infoMsg = $state('');

  const user = $derived(app.user);
  const otherSessionsCount = $derived(app.activeSessions.filter((s) => !s.isCurrent).length);

  $effect(() => {
    if (user?.pendingEmail) {
      awaitingNewEmailCode = true;
      if (!newEmail) newEmail = user.pendingEmail;
    }
  });

  $effect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      cooldown = Math.max(0, cooldown - 1);
    }, 1000);
    return () => clearInterval(timer);
  });

  function clearFeedback() {
    errorMsg = '';
    infoMsg = '';
  }

  function handleError(err: unknown) {
    if (err instanceof ApiError) {
      errorMsg = err.message;
      const details = err.details as { retryAfter?: number } | undefined;
      if (err.status === 429 && details?.retryAfter) {
        cooldown = Math.min(details.retryAfter, 300);
      }
    } else {
      errorMsg = 'Não foi possível concluir agora. Verifique sua conexão.';
    }
  }

  async function sendVerificationCode() {
    clearFeedback();
    loading = true;
    try {
      const res = await api.resendVerification(user?.email);
      cooldown = res.cooldownSeconds || 60;
      infoMsg = 'Enviamos um novo código de 6 dígitos para o seu e-mail.';
    } catch (err) {
      handleError(err);
    } finally {
      loading = false;
    }
  }

  async function confirmCurrentEmail(e: Event) {
    e.preventDefault();
    clearFeedback();
    if (verifyCode.length !== 6) {
      errorMsg = 'Digite os 6 dígitos enviados para o seu e-mail.';
      return;
    }
    loading = true;
    try {
      await app.verifyEmailCode(verifyCode);
      verifyCode = '';
      infoMsg = 'E-mail confirmado.';
    } catch (err) {
      handleError(err);
    } finally {
      loading = false;
    }
  }

  async function submitEmailChange(e: Event) {
    e.preventDefault();
    clearFeedback();
    loading = true;
    try {
      if (!awaitingNewEmailCode) {
        const res = await api.requestEmailChange(newEmail, emailCurrentPassword);
        emailCurrentPassword = '';
        awaitingNewEmailCode = true;
        cooldown = res.cooldownSeconds || 60;
        infoMsg = res.message;
      } else {
        if (emailChangeCode.length !== 6) {
          errorMsg = 'Informe o código de 6 dígitos enviado ao novo e-mail.';
          return;
        }
        await app.confirmEmailChangeCode(emailChangeCode);
        emailChangeCode = '';
        newEmail = '';
        awaitingNewEmailCode = false;
        infoMsg = 'Seu endereço de e-mail foi atualizado e confirmado.';
      }
    } catch (err) {
      handleError(err);
    } finally {
      loading = false;
    }
  }

  async function submitPasswordChange(e: Event) {
    e.preventDefault();
    clearFeedback();
    if (newPassword.length < 8) {
      errorMsg = 'A nova senha deve ter pelo menos 8 caracteres.';
      return;
    }
    loading = true;
    try {
      const res = await api.changePassword(currentPassword, newPassword);
      currentPassword = '';
      newPassword = '';
      infoMsg = res.message;
      await app.loadActiveSessions();
    } catch (err) {
      handleError(err);
    } finally {
      loading = false;
    }
  }

  function formatRelativeDate(iso: string): string {
    try {
      return new Intl.DateTimeFormat('pt-BR', {
        day: '2-digit',
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
      }).format(new Date(iso));
    } catch {
      return iso;
    }
  }
</script>

<!-- Account & Security Sheet (Apple Liquid Glass · 3-tab Segmented Control) -->
<GlassModalSheet
  open={app.showAccountSecuritySheet}
  title="Conta e segurança"
  subtitle={user?.email ?? ''}
  onClose={() => (app.showAccountSecuritySheet = false)}
>
  <div class="space-y-4">
    <SegmentedControl
      options={[
        { value: 'email', label: 'E-mail' },
        { value: 'password', label: 'Senha' },
        { value: 'sessions', label: 'Sessões' }
      ] as const}
      value={tab}
      onChange={(v) => {
        tab = v;
        clearFeedback();
        if (v === 'sessions') void app.loadActiveSessions();
      }}
      ariaLabel="Seção de segurança da conta"
    />

    {#if errorMsg}
      <div
        role="alert"
        class="rounded-[14px] px-4 py-3 text-[13.5px] font-medium"
        style:background="var(--signal-over-soft)"
        style:color="var(--signal-over)"
      >
        {errorMsg}
      </div>
    {/if}

    {#if infoMsg}
      <div
        role="status"
        aria-live="polite"
        class="rounded-[14px] px-4 py-3 text-[13.5px] font-medium"
        style:background="var(--accent-soft)"
        style:color="var(--accent)"
      >
        {infoMsg}
      </div>
    {/if}

    {#if tab === 'email' && user}
      <!-- Current email status -->
      <div class="ios-group p-4 space-y-3">
        <div class="flex items-center justify-between gap-3">
          <div class="min-w-0">
            <span class="block text-[12px] font-medium" style:color="var(--ink-secondary)">
              E-mail atual
            </span>
            <span class="block text-[15px] font-semibold wrap-break-word">{user.email}</span>
          </div>
          {#if user.emailVerified}
            <span
              class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[12px] font-semibold shrink-0"
              style:background="var(--signal-success-soft)"
              style:color="var(--signal-success)"
            >
              <Icon name="check-circle-duotone" size={14} />
              Verificado
            </span>
          {:else}
            <span
              class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[12px] font-semibold shrink-0"
              style:background="var(--meal-amber-soft)"
              style:color="var(--meal-amber)"
            >
              Pendente
            </span>
          {/if}
        </div>

        {#if !user.emailVerified}
          <form onsubmit={confirmCurrentEmail} class="space-y-3 pt-2 border-t">
            <OtpCodeInput
              id="sec-verify-otp"
              value={verifyCode}
              onChange={(v) => (verifyCode = v)}
              disabled={loading}
              label="Confirmar este e-mail (6 dígitos)"
            />
            <div class="flex items-center justify-between gap-2">
              <button
                type="button"
                disabled={cooldown > 0 || loading}
                onclick={sendVerificationCode}
                class="tnum min-h-[44px] text-[13.5px] font-semibold disabled:opacity-50"
                style:color="var(--accent)"
              >
                {cooldown > 0 ? `Reenviar em ${cooldown}s` : 'Enviar novo código'}
              </button>
              <button
                type="submit"
                disabled={loading || verifyCode.length !== 6}
                class="pressable min-h-[44px] px-4 rounded-[12px] text-[14px] font-semibold disabled:opacity-50"
                style:background="var(--accent-fill)"
                style:color="var(--on-accent)"
              >
                Confirmar
              </button>
            </div>
          </form>
        {/if}
      </div>

      <!-- Change email flow -->
      <form id="change-email-form" onsubmit={submitEmailChange} class="ios-group p-4 space-y-3">
        <div>
          <h3 class="text-[15px] font-semibold">Alterar endereço de e-mail</h3>
          <p class="text-[12.5px] mt-0.5" style:color="var(--ink-secondary)">
            {awaitingNewEmailCode
              ? `Digite o código enviado para ${newEmail || user.pendingEmail}`
              : 'Enviaremos um código de confirmação para o novo endereço antes de trocar.'}
          </p>
        </div>

        {#if !awaitingNewEmailCode}
          <div>
            <label for="new-email-input" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
              Novo e-mail
            </label>
            <input
              id="new-email-input"
              type="email"
              required
              bind:value={newEmail}
              placeholder="novo@email.com"
              class="w-full h-[46px] px-3.5 rounded-[12px] border text-[15.5px]"
              style:background="var(--bg-canvas)"
            />
          </div>
          <div>
            <label for="new-email-pass" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
              Confirme sua senha atual
            </label>
            <input
              id="new-email-pass"
              type="password"
              autocomplete="current-password"
              required
              bind:value={emailCurrentPassword}
              placeholder="••••••••"
              class="w-full h-[46px] px-3.5 rounded-[12px] border text-[15.5px]"
              style:background="var(--bg-canvas)"
            />
          </div>
        {:else}
          <OtpCodeInput
            id="confirm-new-email-otp"
            value={emailChangeCode}
            onChange={(v) => (emailChangeCode = v)}
            disabled={loading}
            label="Código enviado ao novo e-mail"
          />
          <button
            type="button"
            onclick={() => {
              awaitingNewEmailCode = false;
              emailChangeCode = '';
            }}
            class="min-h-[38px] text-[13px] font-semibold"
            style:color="var(--ink-secondary)"
          >
            Informar outro e-mail
          </button>
        {/if}
      </form>
    {:else if tab === 'password'}
      <form id="change-password-form" onsubmit={submitPasswordChange} class="ios-group p-4 space-y-3.5">
        <p class="text-[13px] leading-relaxed" style:color="var(--ink-secondary)">
          Ao atualizar sua senha, todas as outras sessões serão encerradas e enviaremos um aviso para o seu e-mail.
        </p>

        <div>
          <label for="cur-pass" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Senha atual
          </label>
          <input
            id="cur-pass"
            type="password"
            autocomplete="current-password"
            required
            bind:value={currentPassword}
            placeholder="••••••••"
            class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
            style:background="var(--bg-canvas)"
          />
        </div>

        <div>
          <label for="next-pass" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Nova senha (mínimo 8 caracteres)
          </label>
          <input
            id="next-pass"
            type="password"
            autocomplete="new-password"
            minlength="8"
            required
            bind:value={newPassword}
            placeholder="••••••••"
            class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
            style:background="var(--bg-canvas)"
          />
        </div>
      </form>
    {:else if tab === 'sessions'}
      <div class="ios-group overflow-hidden divide-y">
        {#if app.sessionsLoading && app.activeSessions.length === 0}
          <div class="p-4 text-[14px]" style:color="var(--ink-secondary)">
            Carregando sessões ativas...
          </div>
        {:else if app.activeSessions.length === 0}
          <div class="p-4 text-[14px]" style:color="var(--ink-secondary)">
            Nenhuma sessão ativa encontrada.
          </div>
        {:else}
          {#each app.activeSessions as sess (sess.familyId)}
            <div class="px-4 py-3.5 flex items-center justify-between gap-3">
              <div class="min-w-0">
                <div class="flex items-center gap-2">
                  <span class="text-[14.5px] font-semibold wrap-break-word">{sess.deviceLabel}</span>
                  {#if sess.isCurrent}
                    <span
                      class="px-2 py-0.5 rounded-full text-[11px] font-semibold shrink-0"
                      style:background="var(--accent-soft)"
                      style:color="var(--accent)"
                    >
                      Este aparelho
                    </span>
                  {/if}
                </div>
                <p class="tnum text-[12px] mt-0.5 wrap-break-word" style:color="var(--ink-secondary)">
                  {sess.ipPrefix ? `${sess.ipPrefix} · ` : ''}Último acesso {formatRelativeDate(sess.lastUsedAt)}
                </p>
              </div>

              {#if !sess.isCurrent}
                <button
                  type="button"
                  onclick={() => app.revokeSessionById(sess.familyId)}
                  class="pressable min-h-[38px] px-3 rounded-full text-[12.5px] font-semibold shrink-0"
                  style:background="var(--signal-over-soft)"
                  style:color="var(--signal-over)"
                >
                  Encerrar
                </button>
              {/if}
            </div>
          {/each}
        {/if}
      </div>
    {/if}
  </div>

  {#snippet footer()}
    {#if tab === 'email' && user?.emailVerified !== false}
      <button
        type="submit"
        form="change-email-form"
        disabled={loading}
        class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-60"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        {loading
          ? 'Aguarde...'
          : awaitingNewEmailCode
            ? 'Confirmar novo e-mail'
            : 'Enviar código para o novo e-mail'}
      </button>
    {:else if tab === 'email'}
      <button
        type="submit"
        form="change-email-form"
        disabled={loading}
        class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-60"
        style:background="var(--bg-well)"
        style:color="var(--ink-primary)"
      >
        {awaitingNewEmailCode ? 'Confirmar novo e-mail' : 'Alterar endereço de e-mail'}
      </button>
    {:else if tab === 'password'}
      <button
        type="submit"
        form="change-password-form"
        disabled={loading}
        class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-60"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        {loading ? 'Salvando...' : 'Atualizar senha'}
      </button>
    {:else if tab === 'sessions'}
      <button
        type="button"
        disabled={loading || otherSessionsCount === 0}
        onclick={() => app.revokeOtherDeviceSessions()}
        class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-50"
        style:background={otherSessionsCount > 0 ? 'var(--signal-over)' : 'var(--bg-well)'}
        style:color={otherSessionsCount > 0 ? 'var(--bg-surface)' : 'var(--ink-secondary)'}
      >
        {otherSessionsCount > 0
          ? `Encerrar outras sessões (${otherSessionsCount})`
          : 'Apenas este aparelho conectado'}
      </button>
    {/if}
  {/snippet}
</GlassModalSheet>
