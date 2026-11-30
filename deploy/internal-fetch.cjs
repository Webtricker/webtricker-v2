/**
 * Self-hosting preload (NODE_OPTIONS=--require). Server-side code calls its own API through the
 * public URL; this sends those calls straight to the local app instead of out through DNS and
 * Nginx. It also lets a build run before the domain points at this server.
 */
const publicOrigin = (process.env.NEXT_PUBLIC_BASE_URL || "").replace(/\/+$/, "");
const internalOrigin = (process.env.INTERNAL_ORIGIN || "").replace(/\/+$/, "");

if (publicOrigin && internalOrigin && typeof globalThis.fetch === "function") {
  const originalFetch = globalThis.fetch;
  const prefix = `${publicOrigin}/api/`;
  const toInternal = (url) => internalOrigin + url.slice(publicOrigin.length);

  globalThis.fetch = function internalFetch(input, init) {
    if (typeof input === "string" || input instanceof URL) {
      const url = String(input);
      if (url.startsWith(prefix)) return originalFetch(toInternal(url), init);
    } else if (input && typeof input.url === "string" && input.url.startsWith(prefix)) {
      return originalFetch(new Request(toInternal(input.url), input), init);
    }
    return originalFetch(input, init);
  };
}
