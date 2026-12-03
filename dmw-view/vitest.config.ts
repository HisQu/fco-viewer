import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

// The view's tests run on the app that hosts it: here, the demo's stand-ins; in DMW, DMW's own parts (its vite.config.ts).
export default defineConfig({
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
    alias: { "regest-view-host": fileURLToPath(new URL("./demo/standInHost.tsx", import.meta.url)) },
  },
});
