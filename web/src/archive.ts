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

type Post = CollectionEntry<'posts'>;
const sections = [
  ['Vehicles & travel', /\b(cars?|vehicles?|moses|plane|jet|travel|drive|driving|truck|garage|flight|motorcycle|thrax|map size)\b/i],
  ['Missions & characters', /\b(heist|robbery|rob|mission|chapter|jason|lucia|nicole|mandy|ending|house|railing|cartel)\b/i],
  ['Secrets & locations', /\b(egg|eggs|secrets?|easter|hidden|mystery|alien|satan|haunted|dexter|locations?|puzzle)\b/i],
  ['Controls & progression', /\b(controls?|stats?|weapons?|wanted|settings|camera|money|cash|glitch|cheats?|tips|mode|health)\b/i],
] as const;
export function sectionOf(post: Post) {
  const title = post.id.replaceAll('-', ' ') + ' ' + post.data.title;
  return sections.find(([, match]) => match.test(title))?.[0] ?? 'More GTA 6 stories';
}

const general = new Set('gta grand theft auto gta6 rockstar games game guide guides gaming how for and the with all best you your from news video walkthrough tips poradnik gry und die der das ein eine jak location locations find code codes ps5 xbox series playstation where what why new get about confirmed details explained hidden secrets secret easter egg eggs tricks every poradniki sekrety lokalizacja tipps finden alle richtig'.split(' '));
function terms(text: string) {
  return new Set((text.toLowerCase().match(/[\p{L}\d]{3,}/gu) ?? []).filter(word => !general.has(word)));
}

// Rank by specific shared phrases and title words. A game name alone is too broad.
export function related(post: Post, candidates: Post[]) {
  const topic = topicOf(post);
  const title = terms(post.data.title);
  const tags = new Set(post.data.tags.map(tag => tag.toLowerCase()));
  return candidates.flatMap(entry => {
    if (entry.id === post.id || entry.data.lang !== post.data.lang || topicOf(entry) !== topic ||
        post.body?.includes(`/${entry.id}/`)) return [];
    const words = [...terms(entry.data.title)].filter(word => title.has(word)).length;
    const phrases = entry.data.tags.filter(tag => tags.has(tag.toLowerCase()) && terms(tag).size > 0).length;
    if (!phrases && words < 2) return [];
    const sameSection = topic === 'gta-6' && sectionOf(post) === sectionOf(entry);
    return [{ entry, score: 3 * phrases + 2 * words + Number(sameSection) }];
  }).sort((a,b) => b.score - a.score || +b.entry.data.pubDate - +a.entry.data.pubDate)
    .slice(0, 3).map(item => item.entry);
}
