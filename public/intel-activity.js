(() => {
  if (navigator.globalPrivacyControl || navigator.doNotTrack === "1") return;
  const sections = new Set(["home", "ai-dynamics", "industry", "policy-intel", "papers", "university-eco", "tech-frontier", "following", "favorites"]);
  let current;
  let disabled = false;

  function send(payload) {
    return fetch("/api/intel/activity", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: payload, keepalive: true,
    });
  }

  function flush(final = false) {
    if (disabled || !current || current.started === null && current.elapsed === 0) return;
    const view = current;
    const visible = view.started === null ? 0 : performance.now() - view.started;
    const seconds = Math.min(3600, Math.floor((view.elapsed + visible) / 1000));
    if (seconds === view.sent) return;
    const payload = JSON.stringify({ visit: view.id, section: view.section, seconds });
    if (final && navigator.sendBeacon("/api/intel/activity", new Blob([payload], { type: "application/json" }))) {
      view.sent = seconds;
      return;
    }
    send(payload).then(response => {
      if (response.ok) view.sent = Math.max(view.sent, seconds);
      if (response.status === 401) disabled = true;
    }).catch(() => {});
  }

  function navigate() {
    const hashSection = location.hash.slice(1).split(/[/?]/, 1)[0];
    const section = hashSection === 'favorites-follows' ? 'following' : sections.has(hashSection) ? hashSection : "home";
    if (current?.section === section) return;
    flush(true);
    current = { id: crypto.randomUUID().replaceAll("-", ""), section, elapsed: 0, sent: -1,
      started: document.visibilityState === "visible" ? performance.now() : null };
    flush();
  }

  const pushState = history.pushState.bind(history);
  history.pushState = (...args) => {
    pushState(...args);
    queueMicrotask(navigate);
  };
  window.addEventListener("popstate", navigate);
  window.addEventListener("hashchange", navigate);
  document.addEventListener("click", event => {
    if (disabled || !event.isTrusted || !(event.target instanceof Element)) return;
    const card = event.target.closest('[data-intelligence-item], a[href^="#home/events/"], a[href^="#ai-dynamics/events/"]');
    const section = card?.closest('[data-page]:not([hidden])')?.getAttribute('data-page');
    const label = card?.querySelector('h3, h4') ?? card?.querySelector('p');
    const detail = label?.textContent?.replace(/\s+/g, ' ').trim();
    if (!sections.has(section) || !detail) return;
    send(JSON.stringify({ visit: crypto.randomUUID().replaceAll('-', ''), section, seconds: 0,
      detail: Array.from(detail).slice(0, 180).join('') })).catch(() => {});
  });
  window.addEventListener("pagehide", () => flush(true));
  window.addEventListener("pageshow", event => {
    if (event.persisted) { current = undefined; navigate(); }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") {
      current.started ??= performance.now();
      flush();
    } else if (current.started !== null) {
      current.elapsed += performance.now() - current.started;
      current.started = null;
      flush(true);
    }
  });
  setInterval(() => {
    if (document.visibilityState === "visible") flush();
  }, 30000);
  navigate();
})();
