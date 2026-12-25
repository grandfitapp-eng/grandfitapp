// Lembretes do GrandFit: importado pelo service worker gerado no build (vite.config.ts).
self.addEventListener('push', (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch {
    // Conteúdo ilegível: o navegador exige uma notificação mesmo assim.
  }
  event.waitUntil(
    self.registration.showNotification(data.title || 'GrandFit', {
      body: data.body || 'Você tem um lembrete.',
      tag: data.tag,
      icon: '/icons/icon-192.png',
      lang: 'pt-BR',
      data: { url: data.url || '/' }
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const target = new URL(event.notification.data?.url || '/', self.location.origin);
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((windows) => {
      const open = windows.find((client) => new URL(client.url).origin === self.location.origin);
      if (open) return open.focus();
      return self.clients.openWindow(target.origin === self.location.origin ? target.href : '/');
    })
  );
});
