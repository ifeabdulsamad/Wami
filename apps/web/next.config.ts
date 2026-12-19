import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  transpilePackages: ["@wami/api-contracts"],
  // Next 16 writes an AGENTS.md into this app on dev/build. This repository keeps
  // agent instructions in the root AGENTS.md only, so both generators are disabled.
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
};

export default nextConfig;
