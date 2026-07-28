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
      { source: "/health", destination: `${API_PROXY_TARGET}/health` },
      { source: "/docs", destination: `${API_PROXY_TARGET}/docs` },
      { source: "/openapi.json", destination: `${API_PROXY_TARGET}/openapi.json` },
    ];
  },
  // Emits .next/standalone for the small production image built in P13.
  output: "standalone",
  eslint: {
    // Lint runs in CI (P13), not on every container build.
    ignoreDuringBuilds: true,
  },
};

export default nextConfig;
