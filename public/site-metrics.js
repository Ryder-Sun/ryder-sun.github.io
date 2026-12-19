(async () => {
  const trial = location.hostname === "intel.ryder-sun-ai.com";
  if (location.hostname !== "ryder-sun-ai.com" && !trial) return;
  const privateIntel = (trial && location.pathname === "/") || location.pathname === "/intel/" || location.pathname === "/intel/index.html";
  const privacy = navigator.globalPrivacyControl ? "gpc" : navigator.doNotTrack === "1" ? "dnt" : "";
  if (privateIntel) document.documentElement.dataset.intelActivity = privacy || "loading";
  if (privacy) return;
  if (privateIntel) {
    try {
      const result = await fetch("/api/intel/status?analytics=1", { cache: "no-store", signal: AbortSignal.timeout(5000) });
      if (!result.ok || !(await result.json()).allowed) {
        document.documentElement.dataset.intelActivity = "disabled";
        return;
      }
    } catch { return; }
    const tracking = document.createElement("script");
    tracking.src = "/intel-activity.js?v=3";
    tracking.addEventListener("load", () => { document.documentElement.dataset.intelActivity = "loaded"; });
    tracking.addEventListener("error", () => { document.documentElement.dataset.intelActivity = "load-error"; });
    document.head.append(tracking);
  }
  const allowed = new Set(["/", "/resources", "/business", "/intel", "/intel-preview", "/project/meldwork", "/project/intelligence-engine", "/legal", "/privacy"]);
  const key = "ryder-site-tab-session";
  let session = crypto.randomUUID();
  try {
    session = sessionStorage.getItem(key) || session;
    sessionStorage.setItem(key, session);
  } catch { /* Count this tab with its in-memory session. */ }
  let current;

  function report(final = false) {
    if (!current) return;
    const seconds = Math.min(3600, Math.floor((current.elapsed + (current.started === null ? 0 : performance.now() - current.started)) / 1000));
    if (seconds === current.sent) return;
    const payload = JSON.stringify({ id: current.id, session, page: current.page, seconds });
    if (final && navigator.sendBeacon("/api/site/metrics", new Blob([payload], { type: "application/json" }))) {
      current.sent = seconds;
      return;
    }
    const view = current;
    fetch("/api/site/metrics", { method: "POST", headers: { "Content-Type": "application/json" }, body: payload, keepalive: true })
      .then(response => { if (response.ok) view.sent = Math.max(view.sent, seconds); }).catch(() => {});
  }

  function openView() {
    const page = privateIntel ? "/intel" : location.pathname.replace(/(?:\.html|\/$)/, "") || "/";
    if (current?.page === page) return;
    report(true);
    current = allowed.has(page) ? { page, id: crypto.randomUUID(), elapsed: 0, sent: -1,
      started: document.visibilityState === "visible" ? performance.now() : null } : undefined;
    if (current && current.started !== null) report();
  }

  function visibility() {
    if (!current) return;
    if (document.visibilityState === "visible") {
      current.started ??= performance.now();
      report();
    } else if (current.started !== null) {
      current.elapsed += performance.now() - current.started;
      current.started = null;
      report(true);
    }
  }
  window.addEventListener("popstate", openView);
  window.addEventListener("route-change", openView);
  window.addEventListener("pagehide", () => report(true));
  window.addEventListener("pageshow", event => { if (event.persisted) { current = undefined; openView(); } });
  document.addEventListener("visibilitychange", visibility);
  setInterval(() => { if (document.visibilityState === "visible") report(); }, 15000);
  openView();
})();
