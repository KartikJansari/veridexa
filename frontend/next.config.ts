import type { NextConfig } from "next";

const isDocker = process.env.DOCKER_BUILD === "true" || process.env.OUTPUT_STANDALONE === "true";

const nextConfig: NextConfig = {
  ...(isDocker ? { output: "standalone" } : {}),
};

export default nextConfig;
