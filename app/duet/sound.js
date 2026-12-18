// The sound of the mixing film. It is four pieces (src/duet_stems.py): the intro runs into the waiting waltz, the waltz goes
// round for as long as the picture takes, one "stir" is laid on every lap of the ladle, and the finale starts when the ladle is
// lifted. Nothing is ever sought back: a long wait is more music, not the same seconds again.
// Every time given here is the film's own clock (seconds since it began, never going back). clockNow says what it is now.
(function (global) {
"use strict";
const here = new URL("audio/", document.currentScript.src || document.baseURI);
const NAMES = ['intro', 'loop', 'stir', 'finale'], LIFT = 9.24, OPEN = 12.8;
let ctx = null, master = null, out = null, bufs = null, loading = null, on = true, live = [], bed = null, clockNow = () => 0, log = [];
function context() {
  if (ctx) return ctx;
  const AC = global.AudioContext || global.webkitAudioContext; if (!AC) return null;
  try { ctx = new AC({ sampleRate: 48000 }); } catch (e) { try { ctx = new AC(); } catch (e2) { return null; } }
  master = ctx.createGain(); master.gain.value = on ? 1 : 0; out = ctx.createGain(); out.connect(master); master.connect(ctx.destination);
  return ctx;
}
function load() {          // fetched and decoded once; safe to call before any tap
  if (loading) return loading;
  if (!context()) return loading = Promise.resolve(false);
  loading = Promise.all(NAMES.map(n => fetch(new URL(n + '.flac', here)).then(r => { if (!r.ok) throw Error(n); return r.arrayBuffer(); }).then(b => ctx.decodeAudioData(b))))
    .then(list => { bufs = Object.fromEntries(NAMES.map((n, i) => [n, list[i]])); return true; }, () => { loading = null; return false; });
  return loading;
}
const at = clock => ctx.currentTime + (clock - clockNow());
function play(name, clock, { offset = 0, loop = false, to = out } = {}) {
  if (!bufs || !ctx || ctx.state !== 'running') return null;
  const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = bufs[name]; s.loop = loop; s.connect(g); g.connect(to);
  let when = at(clock), from = offset; const late = ctx.currentTime - when;
  if (late > 0) { from += late; when = ctx.currentTime; if (!loop && from >= s.buffer.duration) return null; if (loop) from %= s.buffer.duration; }
  s.start(when, from); log.push({ name, clock: +clock.toFixed(3), offset: +offset.toFixed(3), late: +Math.max(0, late).toFixed(3), loop }); const e = { s, g, name }; live.push(e); s.onended = () => { live = live.filter(x => x !== e); };
  return e;
}
function fade(e, clock, seconds) {
  if (!e || !ctx) return; const w = Math.max(ctx.currentTime, at(clock));
  try { e.g.gain.cancelScheduledValues(w); e.g.gain.setValueAtTime(1, w); e.g.gain.linearRampToValueAtTime(0, w + seconds); e.s.stop(w + seconds + .02); } catch (x) {}
}
const api = {
  load,
  get ready() { return !!bufs && !!ctx && ctx.state === 'running'; },
  get state() { return { context: ctx ? ctx.state : 'none', loaded: !!bufs, on, playing: live.map(e => e.name) }; },
  unlock() { if (context() && ctx.state === 'suspended') ctx.resume().catch(() => {}); load(); },          // from a tap: the browser lets sound start
  // the film begins: clock is a function giving its seconds; the bed (intro, then the waltz round and round) starts at 0
  get log() { return log.slice(); },          // every piece that was started in this film: which, at what second of the film, from where in it
  begin(clock) { api.stop(0); clockNow = clock; log = []; if (!bufs || !ctx) return;
    const start = () => { if (!bufs || ctx.state !== 'running') return; const t = Math.max(0, clockNow());
      bed = [play('intro', 0), play('loop', bufs.intro.duration, { loop: true })]; return t; };
    if (ctx.state === 'running') start(); else ctx.resume().then(start, () => {}); },
  lap(clock) { play('stir', clock); },                         // the ladle goes round once more from here
  lift(clock) {                                               // the ladle comes out at this second: the waltz lets go and the finale is laid from there
    for (const e of bed || []) fade(e, clock - .05, .5); bed = null; play('finale', clock); },
  open(clock) {                                               // the bottle is opened now (tapped early, or skipped to): straight to the drop
    for (const e of live) fade(e, clock, .06); bed = null; play('finale', clock, { offset: OPEN - LIFT }); },
  stop(seconds = .05) { for (const e of live) fade(e, clockNow(), seconds); bed = null; live = []; },
  set on(v) { on = !!v; if (master) { master.gain.cancelScheduledValues(ctx.currentTime); master.gain.setTargetAtTime(on ? 1 : 0, ctx.currentTime, .02); } },
  get on() { return on; },
  // for a recording of what is heard: a stream of everything that goes to the speakers
  tap() { if (!context()) return null; const d = ctx.createMediaStreamDestination(); master.connect(d); return d.stream; }
};
global.MixDuetSound = api;
})(globalThis);
