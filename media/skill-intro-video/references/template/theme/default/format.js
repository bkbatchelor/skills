// Shared look for skill introduction videos. Change it in the template, not per video.
const INK = '#e0e0e0', BG = '#0f172a';

// Card with a colored glow.
export const node = (s, label, color, opts) => {
  const c = s.color(color);
  const box = s.box(label, { fill: BG, stroke: c, textColor: INK, iconColor: c, width: 3, ...opts });
  s.draw({ at: opts.at, enter: 'fade' }, (ctx) => {
    ctx.save();
    ctx.shadowColor = c; ctx.shadowBlur = 28; ctx.strokeStyle = c; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.roundRect(box.left, box.top, box.w, box.h, 14);
    ctx.stroke(); ctx.stroke();
    ctx.restore();
  });
  return box;
};

// Dot grid behind every scene. The camera stays still so the grid does not move.
export const dots = (s) => {
  s.camera([]);
  s.ctx.save();
  s.ctx.fillStyle = '#334155';
  for (let x = 20; x < s.W; x += 40) for (let y = 20; y < s.H; y += 40) {
    s.ctx.beginPath(); s.ctx.arc(x, y, 2, 0, Math.PI * 2); s.ctx.fill();
  }
  s.ctx.restore();
};

// Dashed connector.
export const link = (s, from, to, color, opts) =>
  s.arrow(from, to, { color, dashed: true, width: 3, labelColor: color, labelFont: 'mono', ...opts });

// Centered underline, 75% as wide as the text above it.
const under = (s, t, y, opts) =>
  s.line([[960 - t.w * 0.375, y], [960 + t.w * 0.375, y]], { color: 'purple', sfx: false, ...opts });

// Scene title with a purple underline.
export const heading = (s, text, at = -1) => {
  const t = s.text(text, { y: 105, size: 64, font: 'display', at });
  under(s, t, t.bottom + 12, { width: 4, at });
};

// Covers the frame with the background color, for the fade-out and fade-in.
const veil = (s, alpha) => {
  if (alpha <= 0) return;
  s.ctx.save();
  s.ctx.globalAlpha = alpha;
  s.ctx.fillStyle = BG;
  s.ctx.fillRect(0, 0, s.W, s.H);
  s.ctx.restore();
};

// Call last in the scene before the closing frame.
export const fadeOut = (s) => veil(s, s.p(s.dur - 0.9, 0.8));

// Closing frame: the skill name, large, with a purple underline.
export const closing = (s, name) => {
  dots(s);
  const t = s.text(name, { y: 520, size: 180, font: 'display', maxWidth: 1700, at: 0, enter: 'none' });
  under(s, t, 650, { width: 12, at: 0, enter: 'none' });
  veil(s, 1 - s.p(0.2, 1.2));
};

// 1 to 3 equal cards side by side. items: [label, color, icon, at]
export const row = (s, items, y = 540) => items.forEach(([label, color, icon, at], i) =>
  node(s, label, color, { x: 960 + (i - (items.length - 1) / 2) * 600, y, w: 500, h: 240, size: 40, maxWidth: 460, icon, iconSize: 56, at }));

// Cards stacked in the middle. items: [label, color, at]
export const stack = (s, items, top = 360, gap = 200) => items.forEach(([label, color, at], i) =>
  node(s, label, color, { x: 960, y: top + i * gap, w: 1200, h: 130, size: 42, maxWidth: 1160, at }));

// Label for any scene that shows invented data.
export const madeUp = (s) => s.text('Made-up example data', { y: 1015, size: 30, color: 'muted', at: 0.3 });

// Two wide screenshots stacked on the left, two phone screenshots on the right.
// Names are files in assets/ without ".png". Suits wide crops near 3:2 and phone crops near 1:2.2.
export const shots = (s, { wideDark, wideLight, phoneDark, phoneLight }, at) => {
  const img = (name, x, y, h) => s.image(`assets/${name}.png`, { x, y, h, frame: 'card', at });
  img(wideDark, 480, 380, 336);
  img(wideLight, 480, 760, 336);
  img(phoneDark, 1200, 580, 730);
  img(phoneLight, 1620, 580, 730);
};
