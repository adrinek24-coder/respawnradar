import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const posts = defineCollection({
  loader: glob({ pattern: '{de,en,pl}/*.md', base: './src/content/posts' }),
  schema: z.object({
    title: z.string().min(1),
    quickAnswer: z.string().trim().min(1).optional(),
    checklist: z.object({ title: z.string().min(1), items: z.array(z.string().min(1)).min(1) }).optional(),
    route: z.array(z.string().trim().min(1)).min(2).optional(),
    description: z.string().min(1),
    pubDate: z.coerce.date(),
    updatedDate: z.coerce.date().optional(),
    lang: z.enum(['de', 'en', 'pl']),
    category: z.enum(['game', 'hardware', 'deals']),
    tags: z.array(z.string().min(1)).min(1),
    affiliateQuery: z.string().min(1).optional(),
    faq: z.array(z.object({ q: z.string().min(1), a: z.string().min(1) })).min(1),
    image: z.string().url().optional(),
    videoId: z.string().min(5).max(20).optional(),
  }),
});

export const collections = { posts };
