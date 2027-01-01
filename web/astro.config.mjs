import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { loadEnv } from 'vite';

const env = loadEnv(process.env.NODE_ENV ?? 'production', process.cwd(), '');

export default defineConfig({
  site: process.env.SITE_URL || env.SITE_URL || 'https://respawnping.com',
  trailingSlash: 'always',
  integrations: [
    sitemap({
      // Translation pairs are declared in HTML only.
      filter: url => new URL(url).pathname !== "/",
      chunks: Object.fromEntries(["en", "pl", "de"].map(lang => [
        lang, item => new URL(item.url).pathname.startsWith(`/${lang}/`) ? item : undefined,
      ])),
    }),
  ],
});
