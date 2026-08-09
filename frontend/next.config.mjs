/**
 * `next dev` gets its own build directory.
 *
 * Both commands default to `.next`, so running `npm run build` while the dev
 * server is up overwrites the manifest the dev server is serving from. The
 * stylesheet then 404s and the app renders as a white blank page — which looks
 * like a broken application rather than a clobbered cache. Production keeps
 * `.next`, so the Docker image and `next start` are unaffected.
 */
const isDev = process.env.NODE_ENV !== "production";

/**
 * Where the dev server forwards API calls. Only used in development —
 * in production Caddy does this, which is why the two behave identically.
 */
const API_PROXY_TARGET = process.env.API_PROXY_TARGET ?? "http://localhost:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  distDir: isDev ? ".next-dev" : ".next",
  reactStrictMode: true,

  // Standalone output is for our own Docker image. Vercel builds and runs the
  // app its own way and does not want a self-contained server bundle, so leave
  // it off there.
  ...(process.env.VERCEL ? {} : { output: "standalone" }),

  // Deployed frontends need the proxy target to be the public backend URL.
  // Set API_PROXY_TARGET in the host's environment; the same-origin rewrite
  // below then keeps working with no CORS and no rebuild.

  /**
   * Serve the API from the same origin as the app.
   *
   * Without this the client bundle has to hardcode an absolute API host, which
   * only works for whoever the bundle was built for — open the app from another
   * machine on the network and every request goes to *that* machine's
   * localhost. Proxying instead means the app works from any address (LAN IP,
   * tunnel, real domain) with no rebuild and no CORS.
   */
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${API_PROXY_TARGET}/api/:path*` },
      // Documents stored on local disk are served by the API. With Vercel Blob
      // configured the stored URLs are absolute and this route is never hit.
      { source: "/uploads/:path*", destination: `${API_PROXY_TARGET}/uploads/:path*` },
      { source: "/health", destination: `${API_PROXY_TARGET}/health` },
      { source: "/docs", destination: `${API_PROXY_TARGET}/docs` },
      { source: "/openapi.json", destination: `${API_PROXY_TARGET}/openapi.json` },
    ];
  },
  eslint: {
    // Lint runs in CI (P13), not on every container build.
    ignoreDuringBuilds: true,
  },
};

export default nextConfig;
