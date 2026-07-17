/** @type {import('next').NextConfig} */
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
