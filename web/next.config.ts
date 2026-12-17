import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Static pages, built once: the site keeps working when the free Supabase project pauses (slice-06 plan).
  output: "export",
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
