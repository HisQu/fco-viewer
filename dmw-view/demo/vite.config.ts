import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const root = fileURLToPath(new URL(".", import.meta.url));

// The demo: no server, no proxy; it reads its inputs from files. Tailwind reads the package's config one level up.
export default defineConfig({
  root,
  plugins: [react()],
  css: { postcss: fileURLToPath(new URL("..", import.meta.url)) },
  server: { host: "127.0.0.1", port: 5180, strictPort: true, open: false },
  build: { outDir: fileURLToPath(new URL("../dist", import.meta.url)), emptyOutDir: true },
});
