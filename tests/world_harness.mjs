// Runs the simulation block of index.html outside a browser.
//   node world_harness.mjs live <seed> <years> [away]   one world's life, as JSON
//   node world_harness.mjs laws                         small checks of single rules, as JSON
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
(0, eval)(html.match(/<script id="sim">([\s\S]*?)<\/script>/)[1]);
const { World, TRAITS, W, N, SEA, YEAR, WET, MERCY_MAX } = globalThis.Shannadu;
const years = (w, n) => { for (let t = 0; t < n * YEAR; t++) w.step(); return w; };
const traits = w => Object.fromEntries(Object.keys(TRAITS).map(k => [k, +w.mean(k).toFixed(3)]));

function live(seed, span, away) {
  let t = performance.now();
  const w = new World(seed), buildMs = Math.round(performance.now() - t), pops = [], first = traits(w);
  if (away) w.setKeeper(false);
  t = performance.now();
  for (let y = 0; y < span; y++) { years(w, 1); if (y % 10 === 9) pops.push(w.creatures.length); }
  const msPerTick = +((performance.now() - t) / (span * YEAR)).toFixed(3), count = { land: 0, water: 0, river: 0, green: 0 };
  for (let i = 0; i < N; i++) if (w.h[i] > SEA) {
    count.land++; if (w.w[i] > WET) count.water++; if (w.flux[i] > 0.0025) count.river++; if (w.p[i] > 0.3) count.green++;
  }
  return {
    seed, buildMs, msPerTick, pops, first, last: traits(w), count, stats: w.stats, mercies: w.mercies, mercyMax: MERCY_MAX, year: w.year,
    clans: w.clans.filter(c => c.told).map(c => `${c.name}: ${c.count}`), saveKB: Math.round(w.save().length / 1024), log: w.log,
    clanCountsAgree: w.clans.every(k => k.count === w.creatures.filter(c => c.clan === k.id).length),
  };
}

function laws() {
  const out = {}, a = years(new World(7), 3), b = years(new World(7), 3);
  out.sameSeedSameWorld = a.save() === b.save();
  out.otherSeedOtherWorld = a.save() !== years(new World(8), 3).save();

  const kept = World.load(a.save());
  out.saveKeepsEveryone = JSON.stringify(kept.creatures) === JSON.stringify(a.creatures);
  out.savedWorldGoesOn = years(kept, 2).year === 5;
  try { World.load('{"v":99,"world":{"h":[]}}'); out.refusesStrangeSave = false; } catch { out.refusesStrangeSave = true; }

  // One drop on a bare slope must travel to lower ground.
  const s = new World(1);
  s.springs = []; s.w.fill(0);
  for (let i = 0; i < N; i++) s.h[i] = 0.9 - (i % W) * 0.003;
  const start = 50 * W + 40; s.w[start] = 0.2;
  for (let n = 0; n < 15; n++) s.stepWater();   // few enough that the sun has not had it all
  let sum = 0, at = 0; for (let i = 0; i < N; i++) { sum += s.w[i]; at += s.w[i] * (i % W); }
  out.waterMoved = at / sum - 40;
  out.noWaterFromNothing = sum <= 0.2001;

  // Same seedlings, wet ground and dry.
  const g = new World(1), dry = 50 * W + 60, wet = 50 * W + 90;
  for (const [i, m] of [[dry, 0.05], [wet, 0.9]]) { g.h[i] = 0.5; g.w[i] = 0; g.p[i] = 0.2; g.m[i] = m; }
  for (let n = 0; n < 40; n++) g.stepPlants(1);
  out.plants = { wet: g.p[wet], dry: g.p[dry] };

  const mother = a.creatures[0], had = mother.energy = mother.genes.size, child = a.birth(mother);
  out.birth = {
    parentNamed: child.parent === mother.name, named: child.name.length > 1, energyKept: Math.abs(mother.energy + child.energy - had) < 0.02,
    mutated: Object.keys(TRAITS).some(k => child.genes[k] !== mother.genes[k]), distance: a.distance(child.genes, mother.genes),
  };
  a.die(child, 'hunger');
  out.death = { flower: a.bloom[Math.floor(child.y) * W + Math.floor(child.x)] > 0, inBook: a.book.at(-1)[0] === child.name };

  // Sharing: kindness 1 gives, kindness 0 does not, and nothing is created by it.
  const meet = kindness => {
    const k = new World(3), [x, y] = k.creatures, all = { size: 1, speed: 1, sense: 3, fur: 0.3, kindness };
    k.creatures = [x, y];
    Object.assign(x, { x: 80.5, y: 50.5, energy: 0.05, genes: { ...all } }); Object.assign(y, { x: 80.6, y: 50.6, energy: 0.95, genes: { ...all } });
    k.share();
    return { starving: x.energy, total: x.energy + y.energy, gave: y.gave };
  };
  out.kind = meet(1); out.unkind = meet(0);

  // The keeper, faced with a handful of survivors.
  const few = on => {
    const k = new World(5); k.keeperOn = on; k.creatures = k.creatures.slice(0, 5);
    const before = JSON.stringify(k.creatures), lines = k.log.length;
    k.keep();
    return { spent: MERCY_MAX - k.mercies, lines: k.log.length - lines, rain: !!k.rain, untouched: JSON.stringify(k.creatures) === before };
  };
  out.keeperHere = few(true); out.keeperAway = few(false);
  const broke = new World(5); broke.tick = YEAR; broke.mercies = 0;   // year 1: none is earned back this year broke.creatures = broke.creatures.slice(0, 5); broke.keep();
  out.noMercyLeft = !broke.rain && broke.mercies === 0;

  // Everyone gone: the keeper mourns and does not undo it. Much later, strangers arrive.
  const end = new World(6); for (const c of end.creatures) end.die(c, 'hunger'); end.creatures = [];
  years(end, 30); out.goneStaysGone = end.creatures.length === 0;
  years(end, 15); out.strangersCome = end.creatures.length > 0;
  return out;
}

const [mode, seed, span, away] = process.argv.slice(2);
console.log(JSON.stringify(mode === 'laws' ? laws() : live(Number(seed), Number(span), away === 'away')));
