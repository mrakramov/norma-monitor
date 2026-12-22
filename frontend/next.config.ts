import type { NextConfig } from "next";

// Two builds from one codebase:
// - normal: Next.js server; /api/* is forwarded to the backend (no CORS needed)
// - demo (NEXT_PUBLIC_DEMO=1): static files for GitHub Pages, no backend
const DEMO = process.env.NEXT_PUBLIC_DEMO === "1";
const API_URL = process.env.API_URL || "http://localhost:8000";

const nextConfig: NextConfig = DEMO
  ? {
      output: "export",
      basePath: process.env.NEXT_PUBLIC_BASE_PATH || "",
      trailingSlash: true,
      images: { unoptimized: true },
    }
  : {
      output: "standalone",
      async rewrites() {
        return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
      },
    };

export default nextConfig;
