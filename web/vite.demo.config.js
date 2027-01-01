// Builds the static demo page from web/demo/ into web/dist-demo/, which any web host can serve.
//
// "uv run python -m evals.demo_page" makes the data first and then runs this. The short paths
// ("./") let the page work inside a folder, because GitHub Pages serves it under the project name.
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  root: "demo",
  base: "./",
  plugins: [react()],
  build: { outDir: "../dist-demo", emptyOutDir: true },
});
