import { defineConfig } from "vite";

// Fixed asset names keep make_portable.py and the deploy folder stable between builds.
export default defineConfig({
  base: "./",
  build: {
    outDir: "dist",
    emptyOutDir: true,
    rollupOptions: {
      output: {
        entryFileNames: "assets/pdp.js",
        chunkFileNames: "assets/[name].js",
        assetFileNames: "assets/pdp[extname]",
      },
    },
  },
});
