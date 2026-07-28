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

/** @type {import('next').NextConfig} */
const nextConfig = {
  distDir: isDev ? ".next-dev" : ".next",
  reactStrictMode: true,
  // Emits .next/standalone for the small production image built in P13.
  output: "standalone",
  eslint: {
    // Lint runs in CI (P13), not on every container build.
    ignoreDuringBuilds: true,
  },
};

export default nextConfig;
