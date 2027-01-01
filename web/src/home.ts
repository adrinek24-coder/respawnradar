import type { CollectionEntry } from 'astro:content';
import { topicOf } from './archive';

type Post = CollectionEntry<'posts'>;

// Match translation-independent slugs. Keep each distinct guide accessible.
function series(post: Post) {
  const slug = post.id.split('/').pop()!.replace(/^\d{4}-\d{2}-\d{2}-/, '');
  if (slug.startsWith('mobile-suit-gundam-battle-operation-2-')) return 'gundam-battle-operation-2';
  if (/^(gta-6-30-details-|the-best-secrets-in-gta-6-)/.test(slug)) return 'leonida-details';
  return slug;
}

export function homeStories(posts: Post[]) {
  const groups = new Map<string, Post[]>();
  for (const post of posts) {
    const key = series(post);
    const group = groups.get(key);
    if (group) group.push(post);
    else groups.set(key, [post]);
  }
  const stories = [...groups.values()];
  const featured: Post[] = [];
  const topics = new Set<string>();
  const images = new Set<string>();
  for (const group of stories) {
    const [post] = group;
    const topic = topicOf(post);
    const image = post.data.image?.split('?')[0];
    if (group.length > 1 || !image || post.data.videoId || topics.has(topic) || images.has(image)) continue;
    featured.push(post);
    topics.add(topic);
    images.add(image);
    if (featured.length === 3) break;
  }
  return { featured, feed: stories.filter(([post]) => !featured.includes(post)) };
}
