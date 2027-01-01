# RespawnRadar

RespawnRadar publishes gaming, hardware and deals coverage in German, English and Polish. Astro and Tailwind generate static pages. A manual Python job prepares English drafts with Gemini.

## Local development

Use Node.js 24 and Python 3.11 or newer.

```sh
cd web
npm ci
npm run check
npm run build
npm run dev -- --host 0.0.0.0
```

From the repository root, install the bot in a virtual environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r bot/requirements.txt
.venv/bin/python bot/hunter.py --feeds-only
.venv/bin/python bot/hunter.py
```

`--feeds-only` needs network access to the feed providers and makes no Gemini requests or file changes.

## Environment variables

| Variable | Where | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Bot or GitHub Actions secret | Required for article generation. Use a key from a Gemini project eligible for the free tier. |
| `GEMINI_MODEL`, `MAX_POSTS_PER_RUN` | Bot or GitHub Actions variables | Optional. Defaults are `gemini-3.8-flash` and `1`. |
| `SITE_URL` | Web build | Public origin for canonical URLs, OpenGraph, robots and sitemap. Defaults to `https://respawnping.com`. |
| `PUBLIC_OPERATOR_NAME`, `PUBLIC_OPERATOR_ADDRESS`, `PUBLIC_CONTACT_EMAIL` | Web build | Public publisher details for contact, privacy and Impressum. Complete and review the legal text for your operation before launch. |
| `PUBLIC_ADSENSE_CLIENT`, `PUBLIC_ADSENSE_SLOT_TOP`, `PUBLIC_ADSENSE_SLOT_ARTICLE`, `PUBLIC_ADSENSE_SLOT_MOBILE` | Web build | Optional client and numeric placement IDs. Leave unset until AdSense approves the site and any required Google-certified CMP is configured. The slot load button alone does not implement a CMP. |
| `PUBLIC_AMAZON_DE_TAG`, `PUBLIC_AMAZON_US_TAG`, `PUBLIC_ENEBA_REF`, `PUBLIC_G2A_REF` | Web build | Optional affiliate IDs. Confirm the generated tracking URLs against each program's dashboard. |
| `HOST_UID`, `HOST_GID` | Docker | Local user and group IDs |

Copy `web/.env.example` to `web/.env` for local site settings. Add public build variables to your hosting provider and keep secrets out of the repository.

## Deploy and automate

1. Connect the repository to Cloudflare Pages using its Git integration. Set production branch to `main`, root directory to `web`, build command to `npm run build`, output directory to `dist`, and Node version to 24 (via `NODE_VERSION` if needed).
2. Stop any previous Docker publisher before switching. Rebuild with `docker compose -f bot/docker-compose.yml run --build --rm hunter` for one local run, or run **Prepare English drafts** manually with GEMINI_API_KEY configured in Actions. Download english-review or inspect drafts/en locally. No schedule or automated push. Separate Actions runs cannot see earlier uncommitted drafts.
3. Compare the JSON excerpt and original source with current primary evidence. Verify release status, each step, FAQ, image rights, links and dates. Add original observations or reject. Update existing coverage when appropriate. For an approved new article copy only its reviewed Markdown into web/src/content/posts/en/ using the actual publication date in filename and pubDate. Use a pull request. Existing translations stay live.
4. Run npm run check and npm run build in web, then python ../bot/check_site.py. Verify the Cloudflare Pages root redirect after deployment. Hreflang is supplied in HTML only.

## Evidence checks

Eligible feeds are PlayStation Blog, Xbox Wire, PlatinumGames, Factorio and Stardew Valley. Require matching HTTPS article origins and paths, a publication timestamp (Atom update time for Factorio when publication is absent) within 14 days and at least 100 words. The bot uses up to 4,800 characters per source. It may return no draft. The source cap is one per publisher per run.

Before generation the publisher page must respond with HTML without redirects. Its heading must match the feed title, any canonical must agree, and at least 70% of the distinct six-word sequences from the excerpt must occur in page text (minimum 30 sequences). The draft must share subject terms with the source and quoted support is checked against the live text as well as the excerpt. Selected allegation and rumor terms block automated drafting. These checks can reject legitimate stories or miss misleading claims. Manual review remains required.

Each candidate uses at most two logical Gemini calls (draft and separate evidence review, 2,048 output tokens each). Unsupported numbers fail before review. The reviewer must supply verbatim evidence for each field or body line. Code checks quote presence and numbers, while the model evaluates meaning. GTA VI drafts additionally require the live Rockstar launch announcement. It establishes console availability only. This is not independent confirmation of gameplay, image rights or a second editorial opinion. Check quotes in context, dates and platform before approval. A changed source format or unavailable site can prevent drafts. Never publish the JSON evidence file.

## Release checks for seo-recovery

1. Keep production on main until approved. Stop any legacy Docker publisher and leave the scheduled workflow disabled. The replacement workflow is manual only.
2. Build from web with Node 24, SITE_URL=https://respawnping.com and output dist. Check the real contact mailbox and publisher details in src/legal.ts before release.
3. Run python ../bot/check_site.py after the build. The existing sitemap-index.xml points to separate en, pl and de maps. Keep the existing Search Console index submission.
4. On the Pages preview, check / redirects to /en/ with HTTP 301, check /en/topics/gta-6/ search and the five updated links on /en/. Ensure preview hosts are not indexable.
5. After release, verify canonical HTTPS URLs and the www redirect on production. Check robots.txt, sitemap-index.xml and each child map. Inspect the five updated URLs in Search Console before requesting indexing. Compare crawl requests, indexed status and impressions after 14 and 28 days.
