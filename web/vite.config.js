// Builds the page into web/dist, which app/main.py serves.
//
// With "npm run dev" the page runs on its own port, so /check and /ask go on to the web API.
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/check": "http://127.0.0.1:8000", "/ask": "http://127.0.0.1:8000" } },
});
