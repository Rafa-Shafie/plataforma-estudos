// O lado do aparelho no lembrete de revisão (ADR 0055). O service worker gerado na compilação
// carrega este arquivo (vite.config.ts). O aviso traz só a quantidade de cards.

self.addEventListener("push", (evento) => {
  let aviso = { titulo: "Sabiá", corpo: "Há cards para revisar." };
  try {
    aviso = { ...aviso, ...evento.data.json() };
  } catch {
    // Aviso sem texto legível: o iPhone exige que algo apareça, então vai o padrão.
  }
  evento.waitUntil(
    self.registration.showNotification(aviso.titulo, {
      body: aviso.corpo,
      icon: "/icone-192.png",
      tag: "revisao",
    }),
  );
});

self.addEventListener("notificationclick", (evento) => {
  evento.notification.close();
  evento.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((janelas) => {
      const aberta = janelas[0];
      return aberta === undefined ? self.clients.openWindow("/") : aberta.focus();
    }),
  );
});
