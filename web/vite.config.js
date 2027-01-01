// Builds the page into web/dist, which app/main.py serves.
//
// The result screen is the one of the online page, in web/demo/. Its files ask for "./words.js" and
// "./run.js" next to them, and here they get the ones of this app.
// With "npm run dev" the page runs on its own port, so the requests go on to the web API.
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API = "http://127.0.0.1:8000";
const OURS = { "./words.js": "src/words.js", "./run.js": "src/draw.js" };

const sharedScreen = {
  name: "shared-screen",
  enforce: "pre",
  resolveId: (name, from) =>
    OURS[name] && from?.includes("/demo/") ? `${import.meta.dirname}/${OURS[name]}`.replaceAll("\\", "/") : null,
};

export default defineConfig({
  plugins: [sharedScreen, react()],
  server: { proxy: { "/check": API, "/ask": API, "/feedback": API } },
});
