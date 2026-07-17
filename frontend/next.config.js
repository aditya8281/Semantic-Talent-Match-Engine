/** @type {import('next').NextConfig} */
// ponytail: standalone (build-time) captures this into routes manifest.
// For Docker, the Dockerfile sets API_TARGET=http://backend:8000 at build time.
// For local dev (npm run dev), next.config.js is re-read at startup.
const API_TARGET = process.env.API_TARGET || "http://localhost:8000";

const nextConfig = {
  output: "standalone",
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${API_TARGET}/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
