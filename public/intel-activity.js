(() => {
  const sections = new Set(["home", "ai-dynamics", "industry", "policy-intel", "papers"]);
  let current;
  let disabled = false;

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
    fetch("/api/intel/activity", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: payload, keepalive: true,
    }).then(response => {
      if (response.ok) view.sent = Math.max(view.sent, seconds);
      if (response.status === 401) disabled = true;
    }).catch(() => {});
  }

  function navigate() {
    const hash = location.hash.slice(1);
    const section = sections.has(hash) ? hash : "home";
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
