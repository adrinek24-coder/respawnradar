import type { CollectionEntry } from 'astro:content';
import { text, type Lang } from './i18n';

export const size = 21;
export const topics = ['gta-6', 'hardware', 'deals', 'game'] as const;
export type Topic = typeof topics[number];
export function topicOf(post: CollectionEntry<'posts'>): Topic {
  return /\b(?:gta|grand theft auto)[ -]?(?:6|vi)\b/i.test(post.id + ' ' + post.data.title)
    ? 'gta-6' : post.data.category;
}
export function label(lang: Lang, topic: Topic) {
  return topic === 'gta-6' ? 'GTA 6' : text[lang][topic];
}
