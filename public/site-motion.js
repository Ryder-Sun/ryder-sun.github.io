(() => {
  const preferences = matchMedia("(prefers-reduced-motion: reduce)");
  const key = "ryder-transition-destination";
  const root = document.documentElement;
  const path = location.pathname.replace(/\/$/, "") || "/";
  const portfolioPages = new Set(["/", "/resources", "/business", "/intel-preview", "/project/meldwork", "/project/intelligence-engine"]);

  let arrival;
  try {
    arrival = JSON.parse(sessionStorage.getItem(key) || "null");
    sessionStorage.removeItem(key);
  } catch {}

  if (!preferences.matches && arrival?.path === path && Date.now() - arrival.time < 5000) {
    root.dataset.siteMotion = "enter";
    window.addEventListener("DOMContentLoaded", () => {
      // Finish even if a stylesheet is delayed or the animation is interrupted.
      setTimeout(() => { delete root.dataset.siteMotion; }, 430);
    }, { once: true });
  }

  window.addEventListener("pageshow", event => {
    if (event.persisted) delete root.dataset.siteMotion;
  });

  document.addEventListener("click", event => {
    if (preferences.matches || event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey ||
        !(event.target instanceof Element)) return;
    const link = event.target.closest("a[href]");
    if (!link || link.hasAttribute("download") || (link.target && link.target !== "_self")) return;
    const url = new URL(link.href);
    const next = url.pathname.replace(/\/$/, "") || "/";
    if (url.origin !== location.origin || path === next || !portfolioPages.has(path) || !portfolioPages.has(next)) return;
    // The homepage project cards already run their own in-document transition.
    if (next.startsWith("/project/") && path === "/") return;
    event.preventDefault();
    if (root.dataset.siteMotion === "exit") return;
    root.dataset.siteMotion = "exit";
    try { sessionStorage.setItem(key, JSON.stringify({ path: next, time: Date.now() })); } catch {}
    setTimeout(() => location.assign(url.href), 145);
  });
})();
