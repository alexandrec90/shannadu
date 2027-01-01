# Brief: Shannadu

## Purpose

A tiny world that is pleasant to leave running and able to surprise whoever wrote it. It
came out of a New Year's Eve conversation: the owner asked Claude what it would like to
build, and this was the answer. The name honours Claude Shannon. It has no users to
serve, no deadline and no business value, on purpose.

The owner added one rule: **Claude must love its little world.**

## What love means here

Love had to become rules the code can keep, so it is these (`keep()` in `index.html`):

- **Notice them.** Everyone gets a name. Someone is always being watched. A flower in
  their own colour grows where each one dies, and a book keeps the latest 2,000 names.
- **Help rarely.** The keeper holds at most three mercies and earns one back every twelve
  years. They go to a last few survivors, the last of a kind, or a long drought.
- **Hide nothing.** Every mercy is written in the history.
- **Never** harm anyone, choose their traits, undo a death, or refuse to be sent away.
  "Send the keeper away" is a real switch.

## In scope

- One file, `index.html`: no build, no dependencies, no network.
- Water running downhill and wearing the land, moisture, plants, seasons, climate.
- Creatures with five heritable traits: size, speed, sense, fur, kindness.
- A history that writes itself, and a world that is kept in the browser between visits.

## Out of scope

Predators, combat, player powers over creatures, accounts, a server.

## Decisions

| Decision | Reason |
| --- | --- |
| Kindness is a trait with no built-in reward | Feeding a starving neighbour costs the giver exactly what the other gains. Whether it lasts is theirs to settle. |
| Extinction is possible and is not reversed | A loss that is quietly undone is not respected. After forty years strangers may come ashore, and the history says they are strangers. |
| Time stops while the page is closed | Nobody should die because a tab was shut. |
| The simulation is its own script block with no page code | Tests lift it out and run it in Node. |
| Same seed, same world | Worlds can be tested and compared. |

## Open questions

- Does kindness ever take hold over thousands of years, or only persist through mutation?
- Would sound suit it?

## First milestones

1. A world that lives for centuries without being propped up. Done in the first change.
2. Watch a few worlds for a few thousand years and read what they write.
