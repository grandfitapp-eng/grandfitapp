<script lang="ts">
  import { api, ApiError } from '../api/client';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import OtpCodeInput from '../components/OtpCodeInput.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app, type AuthSheetView } from '../state/appState.svelte';

  let view = $state<AuthSheetView>(app.authSheetView);
  let displayName = $state('');
  let email = $state(app.user?.email ?? '');
  let password = $state('');
  let newPassword = $state('');
  let otpCode = $state('');
  let otpStepSent = $state(false);
  let forgotStepSent = $state(false);
  let errorMsg = $state('');
  let infoMsg = $state('');
  let loading = $state(false);
  let submitState = $state<MorphButtonState>('idle');
  let cooldown = $state(0);

  $effect(() => {
    view = app.authSheetView;
    submitState = 'idle';
    if (app.user?.email && !email) {
      email = app.user.email;
    }
    if (app.authSheetView === 'verify_email') {
      cooldown = 60;
    }
  });

  $effect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      cooldown = Math.max(0, cooldown - 1);
    }, 1000);
    return () => clearInterval(timer);
  });

  function switchView(next: AuthSheetView) {
    view = next;
    app.authSheetView = next;
    errorMsg = '';
    infoMsg = '';
    otpCode = '';
    if (next === 'login_otp') otpStepSent = false;
    if (next === 'forgot_password') forgotStepSent = false;
  }

  const sheetTitle = $derived.by(() => {
    switch (view) {
      case 'register':
        return 'Criar conta';
      case 'login':
        return 'Entrar';
      case 'login_otp':
        return 'Entrar com código';
      case 'forgot_password':
        return 'Redefinir senha';
      case 'verify_email':
        return 'Confirmar e-mail';
    }
  });

  const sheetSubtitle = $derived.by(() => {
    switch (view) {
      case 'register':
      case 'login':
        return 'Sincronize seus registros na nuvem';
      case 'login_otp':
        return otpStepSent
          ? 'Digite os 6 dígitos enviados ao seu e-mail'
          : 'Acesse sem senha com código de uso único';
      case 'forgot_password':
        return forgotStepSent
          ? 'Digite o código e escolha sua nova senha'
          : 'Enviaremos um código de 6 dígitos no e-mail';
      case 'verify_email':
        return 'Proteja sua conta e a recuperação de acesso';
    }
  });

  const primaryCtaLabel = $derived.by(() => {
    switch (view) {
      case 'register':
        return 'Criar conta e continuar';
      case 'login':
        return 'Entrar';
      case 'login_otp':
        return otpStepSent ? 'Confirmar e entrar' : 'Enviar código por e-mail';
      case 'forgot_password':
        return forgotStepSent ? 'Salvar nova senha' : 'Enviar código de recuperação';
      case 'verify_email':
        return 'Confirmar e-mail';
    }
  });

  function handleError(err: unknown) {
    if (err instanceof ApiError) {
      errorMsg =
        view === 'register' && err.status === 403
          ? 'O cadastro de novas contas ainda está fechado. Se você já tem uma, toque em “Já tenho conta”.'
          : err.message;
      const details = err.details as { retryAfter?: number } | undefined;
      if (err.status === 429 && details?.retryAfter) {
        cooldown = Math.min(details.retryAfter, 300);
      }
    } else {
      errorMsg = 'Não foi possível conectar ao servidor. Tente novamente.';
    }
  }

  async function handleResend() {
    if (cooldown > 0 || loading) return;
    errorMsg = '';
    infoMsg = '';
    loading = true;
    try {
      let res;
      if (view === 'verify_email') {
        res = await api.resendVerification(email || app.user?.email);
      } else if (view === 'login_otp') {
        res = await api.requestLoginOtp(email);
      } else {
        res = await api.forgotPassword(email);
      }
      cooldown = res.cooldownSeconds || 60;
      infoMsg = res.message;
    } catch (err) {
      handleError(err);
    } finally {
      loading = false;
    }
  }

  async function submit(e: Event) {
    e.preventDefault();
    errorMsg = '';
    infoMsg = '';
    loading = true;
    submitState = 'loading';
    try {
      if (view === 'register') {
        if (!displayName.trim()) {
          errorMsg = 'Informe seu nome.';
          submitState = 'idle';
          return;
        }
        await app.registerAccount(email, password, displayName);
        password = '';
        cooldown = 60;
        infoMsg = `Enviamos um código de 6 dígitos para ${email.trim().toLowerCase()}.`;
        submitState = 'idle';
      } else if (view === 'login') {
        await app.loginAccount(email, password);
        password = '';
        submitState = 'success';
      } else if (view === 'verify_email') {
        if (otpCode.length !== 6) {
          errorMsg = 'Digite os 6 dígitos enviados para o seu e-mail.';
          submitState = 'idle';
          return;
        }
        await app.verifyEmailCode(otpCode, email || app.user?.email);
        otpCode = '';
        submitState = 'success';
      } else if (view === 'login_otp') {
        if (!otpStepSent) {
          const res = await api.requestLoginOtp(email);
          otpStepSent = true;
          cooldown = res.cooldownSeconds || 60;
          infoMsg = res.message;
          submitState = 'idle';
        } else {
          if (otpCode.length !== 6) {
            errorMsg = 'Digite os 6 dígitos enviados para o seu e-mail.';
            submitState = 'idle';
            return;
          }
          await app.loginWithEmailOtp(email, otpCode);
          otpCode = '';
          submitState = 'success';
        }
      } else if (view === 'forgot_password') {
        if (!forgotStepSent) {
          const res = await api.forgotPassword(email);
          forgotStepSent = true;
          cooldown = res.cooldownSeconds || 60;
          infoMsg = res.message;
          submitState = 'idle';
        } else {
          if (otpCode.length !== 6) {
            errorMsg = 'Digite os 6 dígitos enviados para o seu e-mail.';
            submitState = 'idle';
            return;
          }
          if (newPassword.length < 8) {
            errorMsg = 'A nova senha deve ter pelo menos 8 caracteres.';
            submitState = 'idle';
            return;
          }
          await app.resetPasswordWithCode(email, otpCode, newPassword);
          otpCode = '';
          newPassword = '';
          submitState = 'success';
        }
      }
    } catch (err) {
      submitState = 'idle';
      handleError(err);
    } finally {
      loading = false;
    }
  }
</script>

<!-- Complete Hybrid Email Auth Sheet (Apple Liquid Glass · 1 primary CTA per view) -->
<GlassModalSheet
  open={app.showAuthSheet}
  title={sheetTitle}
  subtitle={sheetSubtitle}
  onClose={() => (app.showAuthSheet = false)}
>
  <form id="auth-form" onsubmit={submit} class="space-y-4">
    {#if view === 'register' || view === 'login'}
      <SegmentedControl
        options={[
          { value: 'register', label: 'Criar conta' },
          { value: 'login', label: 'Já tenho conta' }
        ] as const}
        value={view}
        onChange={(v) => switchView(v)}
        ariaLabel="Tipo de acesso"
      />
    {:else if view !== 'verify_email'}
      <button
        type="button"
        onclick={() => switchView('login')}
        class="inline-flex items-center gap-1.5 text-[13.5px] font-semibold min-h-[36px]"
        style:color="var(--accent)"
      >
        <Icon name="arrow-left-bold" size={14} />
        Voltar para entrar com senha
      </button>
    {/if}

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
        class="rounded-[14px] px-4 py-3 text-[13.5px] font-medium flex items-start gap-2.5"
        style:background="var(--accent-soft)"
        style:color="var(--accent)"
      >
        <span class="shrink-0 mt-0.5"><Icon name="envelope-simple-duotone" size={18} /></span>
        <span>{infoMsg}</span>
      </div>
    {/if}

    {#if view === 'register'}
      <div>
        <label for="auth-name" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          Seu nome
        </label>
        <input
          id="auth-name"
          type="text"
          autocomplete="name"
          required
          bind:value={displayName}
          placeholder="Ex.: Marina Silva"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>

      <div>
        <label for="auth-email" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          E-mail
        </label>
        <input
          id="auth-email"
          type="email"
          autocomplete="email"
          required
          bind:value={email}
          placeholder="voce@email.com"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>

      <div>
        <label for="auth-pass" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          Senha (mínimo 8 caracteres)
        </label>
        <input
          id="auth-pass"
          type="password"
          autocomplete="new-password"
          minlength="8"
          required
          bind:value={password}
          placeholder="••••••••"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>
    {:else if view === 'login'}
      <div>
        <label for="auth-email" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          E-mail
        </label>
        <input
          id="auth-email"
          type="email"
          autocomplete="email"
          required
          bind:value={email}
          placeholder="voce@email.com"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>

      <div>
        <div class="flex items-center justify-between mb-1.5">
          <label for="auth-pass" class="text-[13px] font-semibold" style:color="var(--ink-secondary)">
            Senha
          </label>
          <button
            type="button"
            onclick={() => switchView('forgot_password')}
            class="text-[13px] font-semibold"
            style:color="var(--accent)"
          >
            Esqueci minha senha
          </button>
        </div>
        <input
          id="auth-pass"
          type="password"
          autocomplete="current-password"
          required
          bind:value={password}
          placeholder="••••••••"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>

      <div class="pt-1 flex justify-center">
        <button
          type="button"
          onclick={() => switchView('login_otp')}
          class="inline-flex items-center gap-2 min-h-[44px] px-3 text-[14px] font-semibold"
          style:color="var(--accent)"
        >
          <Icon name="envelope-simple-duotone" size={18} />
          Entrar com código por e-mail
        </button>
      </div>
    {:else if view === 'verify_email'}
      <div class="ios-group p-3.5 flex items-center gap-3">
        <span
          class="flex items-center justify-center w-10 h-10 rounded-[12px] shrink-0"
          style:background="var(--accent-soft)"
          style:color="var(--accent)"
        >
          <Icon name="envelope-simple-duotone" size={20} />
        </span>
        <div class="min-w-0">
          <p class="text-[13.5px] font-semibold wrap-break-word">{app.user?.email || email}</p>
          <p class="text-[12.5px]" style:color="var(--ink-secondary)">
            Digite o código de 6 dígitos enviado para sua caixa de entrada
          </p>
        </div>
      </div>

      <OtpCodeInput
        id="verify-email-otp"
        value={otpCode}
        onChange={(v) => (otpCode = v)}
        disabled={loading}
      />

      <div class="flex items-center justify-between gap-2 pt-1">
        <button
          type="button"
          disabled={cooldown > 0 || loading}
          onclick={handleResend}
          class="tnum min-h-[44px] text-[13.5px] font-semibold disabled:opacity-50"
          style:color="var(--accent)"
        >
          {cooldown > 0 ? `Reenviar em ${cooldown}s` : 'Reenviar código'}
        </button>

        <button
          type="button"
          onclick={() => (app.showAuthSheet = false)}
          class="min-h-[44px] text-[13.5px] font-medium"
          style:color="var(--ink-secondary)"
        >
          Confirmar depois
        </button>
      </div>
    {:else if view === 'login_otp'}
      <div>
        <label for="otp-email" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          E-mail da conta
        </label>
        <input
          id="otp-email"
          type="email"
          autocomplete="email"
          required
          disabled={otpStepSent}
          bind:value={email}
          placeholder="voce@email.com"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px] disabled:opacity-70"
          style:background="var(--bg-surface)"
        />
      </div>

      {#if otpStepSent}
        <OtpCodeInput
          id="login-otp-code"
          value={otpCode}
          onChange={(v) => (otpCode = v)}
          disabled={loading}
        />

        <div class="flex items-center justify-between gap-2">
          <button
            type="button"
            disabled={cooldown > 0 || loading}
            onclick={handleResend}
            class="tnum min-h-[44px] text-[13.5px] font-semibold disabled:opacity-50"
            style:color="var(--accent)"
          >
            {cooldown > 0 ? `Reenviar em ${cooldown}s` : 'Reenviar código'}
          </button>

          <button
            type="button"
            onclick={() => {
              otpStepSent = false;
              otpCode = '';
              infoMsg = '';
            }}
            class="min-h-[44px] text-[13.5px] font-medium"
            style:color="var(--ink-secondary)"
          >
            Trocar e-mail
          </button>
        </div>
      {/if}
    {:else if view === 'forgot_password'}
      <div>
        <label for="forgot-email" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          E-mail da conta
        </label>
        <input
          id="forgot-email"
          type="email"
          autocomplete="email"
          required
          disabled={forgotStepSent}
          bind:value={email}
          placeholder="voce@email.com"
          class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px] disabled:opacity-70"
          style:background="var(--bg-surface)"
        />
      </div>

      {#if forgotStepSent}
        <OtpCodeInput
          id="reset-otp-code"
          value={otpCode}
          onChange={(v) => (otpCode = v)}
          disabled={loading}
          label="Código de recuperação (6 dígitos)"
        />

        <div>
          <label for="reset-new-pass" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Nova senha (mínimo 8 caracteres)
          </label>
          <input
            id="reset-new-pass"
            type="password"
            autocomplete="new-password"
            minlength="8"
            required
            bind:value={newPassword}
            placeholder="••••••••"
            class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
            style:background="var(--bg-surface)"
          />
        </div>

        <button
          type="button"
          disabled={cooldown > 0 || loading}
          onclick={handleResend}
          class="tnum min-h-[44px] text-[13.5px] font-semibold disabled:opacity-50"
          style:color="var(--accent)"
        >
          {cooldown > 0 ? `Reenviar em ${cooldown}s` : 'Reenviar código'}
        </button>
      {/if}
    {/if}
  </form>

  {#snippet footer()}
    <MorphButton
      type="submit"
      form="auth-form"
      state={loading ? 'loading' : submitState}
      label={primaryCtaLabel}
      loadingLabel="Aguarde..."
      successLabel="Pronto"
    />
  {/snippet}
</GlassModalSheet>
