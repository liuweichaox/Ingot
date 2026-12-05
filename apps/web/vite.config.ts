import tailwindcss from "@tailwindcss/vite";
import {defineConfig} from "vite";

export default defineConfig({
  plugins: [tailwindcss()],
  server: {
    fs: {allow: ["../.."]},
    proxy: {"/api": "http://127.0.0.1:8000"},
  },
});
