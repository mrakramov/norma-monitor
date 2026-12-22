import type { NextConfig } from "next";

// The browser talks to /api/* on the same origin; Next.js forwards it to the
// backend, so no CORS setup is needed in production.
const API_URL = process.env.API_URL || "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
  },
};

export default nextConfig;
