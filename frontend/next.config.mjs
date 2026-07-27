/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Emits .next/standalone for the small production image built in P13.
  output: "standalone",
  eslint: {
    // Lint runs in CI (P13), not on every container build.
    ignoreDuringBuilds: true,
  },
};

export default nextConfig;
