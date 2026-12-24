// shot-list.mjs — which shot sizes and camera moves a drawn beat is cut into (owner 24/12: "góc cam các kiểu thì sao").
// Before this every beat was one full shot with the same slow push. tools/comic-history/shots.py frames each entry.
const CARDS = ['stamp', 'counter', 'prop'];
const READ = 1.5;                                   // shortest time a card stays before a close-up takes over
const HOOK = 2.0;                                   // the opening card and year tag are read by then
const DISASTER = ['water', 'burst', 'collapse', 'fire'];
const r1 = (x) => Math.round(x * 10) / 10;

const wide = (move = 'push') => ({ size: 'wide', on: 'all', move });
const shot = (size, on, move = 'push', more = {}) => (on ? { size, on, move, ...more } : wide(move));

// The order of shots of one beat. `a` leads the beat, `b` is whoever stands with them.
function pattern({ i, last, twist, effect, a, b }) {
  const other = b || a;
  const detail = effect === 'geese' ? shot('detail', 'geese') : null;   // a fire fills the street: a close frame of it shows bodies
  if (i === 0) return [shot('medium', a), shot('close', a), wide('pull')];
  if (last) return [shot('medium', other), wide('pull'), shot('close', a)];
  if (twist) return [detail || shot('medium', a, 'push', { roll: -3 }), shot('close', a, 'push', { roll: 4 }), wide('pull')];
  if (detail) return [wide(), detail, shot('close', a)];
  if (DISASTER.includes(effect)) {
    if (!a) return [wide(), wide('pull')];
    return i % 2 ? [wide(), shot('close', a), wide('pull')] : [shot('close', a, 'pull'), wide(), shot('medium', other)];
  }
  const turns = [
    [wide(), shot('close', a), shot('medium', other, 'pull')],
    [shot('close', other, 'pull'), wide(), shot('close', a)],
    [shot('medium', a, 'tilt'), shot('close', other), wide('pull')],
    [b ? shot('medium', a, 'pan', { to: b }) : shot('medium', a), shot('close', a), wide('pull')],
  ];
  return turns[(i - 1) % turns.length];
}

// Cut times and shots for one beat. Cards that would force a close-up wide leave at the cut.
export function shotList({ i, total, role, effect, seconds, events, previous }) {
  const running = new Set(events.filter((e) => e.do === 'puppet' && (e.then || []).some((t) => t.act === 'run')).map((e) => e.who));
  // Nobody who is running off gets a close-up: the frame could not keep them.
  const [a, b] = events.filter((e) => e.do === 'puppet' && !running.has(e.who)).map((e) => e.who);
  // The opening gets its close-up sooner: a face fills the screen as soon as the hook card has gone.
  const count = seconds >= 7.2 ? 3 : seconds >= (i === 0 ? 2.8 : 3.6) ? 2 : 1;
  let list = pattern({ i, last: i === total - 1 || role === 'payoff', twist: role === 'twist', effect, a, b }).slice(0, count);
  const same = (x, y) => x && y && x.size === y.size && x.on === y.on;
  if (same(list[0], previous)) list = list.length > 1 ? [list[1], list[0], ...list.slice(2)] : [wide('pull')];

  // Two looks alike in a row (nobody left to go close on): pull back instead of pushing again.
  list.forEach((spec, k) => {
    const before = k ? list[k - 1] : previous;
    if (same(spec, before) && spec.move === before.move) list[k] = { ...spec, move: spec.move === 'pull' ? 'push' : 'pull' };
  });

  const cards = events.filter((e) => CARDS.includes(e.do));
  const cuts = [0];
  for (let k = 1; k < list.length; k += 1) {
    let at = i === 0 && k === 1 ? Math.min(HOOK, seconds - 0.9) : (seconds * k) / list.length;
    const near = i === 0 && k === 1 ? null : cards.find((c) => Math.abs(c.at - at) <= 0.9 && c.at - cuts[k - 1] >= 1.8 && seconds - c.at >= 1.6);
    if (near) at = near.at - 0.05;
    cuts.push(r1(at));
  }
  return list.map((spec, k) => {
    const at = cuts[k];
    if (k && ['close', 'detail'].includes(spec.size)) {
      for (const c of cards) {
        if (c.at >= at || c.id || (c.until ?? Infinity) <= at) continue;     // a card about to tear stays
        if (at - c.at >= READ) c.until = r1(at - 0.1);
      }
    }
    return { at, ...spec };
  });
}
