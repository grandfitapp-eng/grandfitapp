import { ApiError, api } from '../api/client';

const INSTALL_TIMEOUT_MS = 20_000;

export type PushStatus = 'unsupported' | 'needs-install' | 'denied' | 'off' | 'on';

function isAppleMobile(): boolean {
  return (
    /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
  );
}

function isInstalled(): boolean {
  return window.matchMedia('(display-mode: standalone)').matches;
}

function isSupported(): boolean {
  return 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
}

async function currentSubscription(): Promise<PushSubscription | null> {
  if (!isSupported()) return null;
  const registration = await navigator.serviceWorker.getRegistration();
  return (await registration?.pushManager.getSubscription()) ?? null;
}

export async function getPushStatus(): Promise<PushStatus> {
  // No iPhone, a Apple só libera notificações para o app instalado na tela de início.
  if (isAppleMobile() && !isInstalled()) return 'needs-install';
  if (!isSupported()) return 'unsupported';
  if (Notification.permission === 'denied') return 'denied';
  if (Notification.permission === 'granted' && (await currentSubscription())) return 'on';
  return 'off';
}

function decodeKey(base64url: string): Uint8Array<ArrayBuffer> {
  const base64 = base64url.replace(/-/g, '+').replace(/_/g, '/');
  return Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
}

function sameKey(current: ArrayBuffer | null, expected: Uint8Array): boolean {
  if (!current) return true;
  const bytes = new Uint8Array(current);
  return bytes.length === expected.length && bytes.every((byte, i) => byte === expected[i]);
}

/** Na primeira abertura o app ainda está se instalando, e assinar antes do fim dá erro. */
async function activeRegistration(): Promise<ServiceWorkerRegistration | null> {
  if (!(await navigator.serviceWorker.getRegistration())) return null;
  const timeout = new Promise<null>((resolve) => setTimeout(() => resolve(null), INSTALL_TIMEOUT_MS));
  return Promise.race([navigator.serviceWorker.ready, timeout]);
}

async function subscribeDevice(): Promise<void> {
  const { publicKey } = await api.request<{ publicKey: string | null }>('/api/v1/push');
  if (!publicKey) {
    throw new ApiError(409, 'PUSH_DISABLED', 'As notificações não estão disponíveis agora.');
  }
  const registration = await activeRegistration();
  if (!registration) {
    throw new ApiError(0, 'NO_WORKER', 'Recarregue o app e tente ativar de novo.');
  }
  const applicationServerKey = decodeKey(publicKey);
  let subscription = await registration.pushManager.getSubscription();
  if (subscription && !sameKey(subscription.options.applicationServerKey, applicationServerKey)) {
    await subscription.unsubscribe();
    subscription = null;
  }
  subscription ??= await registration.pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey
  });
  const { endpoint, keys } = subscription.toJSON();
  try {
    await api.request<void>('/api/v1/push/subscriptions', {
      method: 'POST',
      body: { endpoint, keys, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone }
    });
  } catch (error) {
    // Recusada pelo servidor: não deixa o aparelho parecendo ativo.
    if (error instanceof ApiError) await subscription.unsubscribe();
    throw error;
  }
}

/** Pede permissão e registra o aparelho. Precisa ser chamada a partir de um toque. */
export async function enablePush(): Promise<PushStatus> {
  if ((await Notification.requestPermission()) !== 'granted') return getPushStatus();
  await subscribeDevice();
  return 'on';
}

/** Desliga as notificações neste aparelho, sem apagar os lembretes. */
export async function detachDevice(): Promise<void> {
  const subscription = await currentSubscription();
  if (!subscription) return;
  const { endpoint } = subscription;
  await subscription.unsubscribe();
  await api.request<void>('/api/v1/push/subscriptions', { method: 'DELETE', body: { endpoint } });
}

/** Navegadores trocam a assinatura sem avisar: ao abrir o app, reenvia a atual. */
export async function refreshDevice(): Promise<void> {
  if ((await getPushStatus()) === 'on') await subscribeDevice();
}
