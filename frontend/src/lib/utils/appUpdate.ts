import { app } from '../state/appState.svelte';

const RESTORE_TAB_KEY = 'grandfit_restore_tab';
const CHECK_INTERVAL_MS = 60 * 60 * 1000;
/** Versões anteriores guardavam respostas da conta no cache do navegador. */
const OLD_CACHES = ['grandfit-api-v1', 'grandfit-catalog-v1'];
/** Logo após abrir, sem nenhum toque, dá para trocar de versão sem atrapalhar. */
const JUST_OPENED_MS = 15_000;
const IDLE_BEFORE_RELOAD_MS = 30 * 60 * 1000;

/**
 * F34: troca de versão sem tela em branco. Quando a versão nova assume, os arquivos da antiga saem
 * do aparelho. Se a tela tocada era um deles, o app recarrega e volta para a mesma aba.
 */
export function watchAppUpdates() {
  const tab = sessionStorage.getItem(RESTORE_TAB_KEY);
  sessionStorage.removeItem(RESTORE_TAB_KEY);
  if (tab === 'workout' || tab === 'progress' || tab === 'community' || tab === 'profile') app.activeTab = tab;

  if (!('serviceWorker' in navigator)) return;
  const worker = navigator.serviceWorker;
  for (const name of OLD_CACHES) void caches.delete(name).catch(() => {});
  let newVersionReady = false;
  let hadVersion = worker.controller !== null;
  let hiddenAt = Date.now();
  let checkedAt = Date.now();

  const reload = () => {
    sessionStorage.setItem(RESTORE_TAB_KEY, app.activeTab);
    location.reload();
  };

  let touched = false;
  for (const event of ['pointerdown', 'keydown']) {
    window.addEventListener(event, () => (touched = true), { once: true, capture: true });
  }

  worker.addEventListener('controllerchange', () => {
    newVersionReady = hadVersion;
    hadVersion = true;
    if (!newVersionReady) return;
    if (!touched && performance.now() < JUST_OPENED_MS) reload();
    else {
      app.showToast('Versão nova do app pronta', { undoLabel: 'Atualizar', onUndo: reload, durationMs: 10_000 });
    }
  });

  window.addEventListener('vite:preloadError', () => {
    if (newVersionReady) reload();
  });

  // Apps instalados ficam dias abertos em segundo plano: procura versão nova ao voltar.
  document.addEventListener('visibilitychange', () => {
    const now = Date.now();
    if (document.visibilityState === 'hidden') {
      hiddenAt = now;
      return;
    }
    if (newVersionReady && now - hiddenAt > IDLE_BEFORE_RELOAD_MS) {
      reload();
    } else if (now - checkedAt > CHECK_INTERVAL_MS) {
      checkedAt = now;
      void worker.getRegistration().then((registration) => registration?.update()).catch(() => {});
    }
  });
}
