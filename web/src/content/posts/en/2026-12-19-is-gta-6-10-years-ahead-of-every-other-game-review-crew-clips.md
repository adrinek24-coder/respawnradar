---
title: "GTA 6 world detail — how Rockstar decides where to stop"
description: "Rob Nelson on console memory, NPC behavior and the limits of drawing performance conclusions from gameplay footage."
quickAnswer: "Rockstar North’s Rob Nelson described a design problem. More memory lets a team add interactions, but each new behavior can affect several other systems. Visual detail alone cannot tell you the cost of running them."
tags: ["GTA 6", "World simulation"]
affiliateQuery: "World simulation"
faq: [{"q": "Can a short video establish a CPU bottleneck?", "a": "No. Identifying the limiting component requires measurements that separate processor, graphics and loading work."}]
lang: "en"
pubDate: "2026-12-19"
category: "game"
updatedDate: "2027-01-01"
---

## What Nelson actually described

In an interview with GamesRadar+, Nelson compared the constraints of GTA 5 on the PS3 generation with the additional memory available for Red Dead Redemption 2 on PS4. His example involved richer NPC behavior interacting with the honor and law systems in Red Dead Redemption 2.

That example explains the trade-off without assuming GTA 6 uses the same systems. A character noticing an action is one behavior. Deciding who remembers it, how the world reacts and what happens if the player leaves creates more cases to design and test.

## How to compare clips of the same location

| Observation | What to keep constant | What remains unknown |
| --- | --- | --- |
| Traffic density | Junction, camera and in-game time | CPU time spent on each driver |
| Pedestrians reacting | Character, action and mission state | How much of the response is scripted |
| Objects appearing in the distance | Route, speed and platform | Memory allocation and loading strategy |

Try a second pass along the same route before calling a one-off reaction a persistent feature. A frame-rate counter can show a slowdown but cannot isolate its cause. We dropped the earlier numerical lead over other games because there was no common benchmark.

For the wider design debate, read [what Rockstar confirms about Leonida](/en/2026-12-20-did-gta-6-just-break-aaa-gaming-forever-review-crew/).

## Sources

- [GamesRadar+ — interview with Rob Nelson](<https://www.gamesradar.com/games/grand-theft-auto/gta-6-boss-says-its-harder-to-know-where-to-stop-with-complexity-in-games-as-new-consoles-like-ps6-and-xbox-helix-loom/>)
