// Same look as the agentic-library explainer video.
const INK = '#e0e0e0', BG = '#0f172a';

// Box with the coloured glow the README images use.
const node = (s, label, color, opts) => {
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
const dots = (s) => {
  s.camera([]);
  s.ctx.save();
  s.ctx.fillStyle = '#334155';
  for (let x = 20; x < s.W; x += 40) for (let y = 20; y < s.H; y += 40) {
    s.ctx.beginPath(); s.ctx.arc(x, y, 2, 0, Math.PI * 2); s.ctx.fill();
  }
  s.ctx.restore();
};
const link = (s, from, to, color, opts) =>
  s.arrow(from, to, { color, dashed: true, width: 3, labelColor: color, labelFont: 'mono', ...opts });
const heading = (s, text, at = 0.2) => {
  const t = s.text(text, { y: 105, size: 64, font: 'display', at });
  s.line([[860, t.bottom + 12], [1060, t.bottom + 12]], { color: 'purple', width: 4, at, sfx: false });
};
const wire = (s, points, color, at, opts) => s.line(points, { color, width: 3, at, sfx: false, ...opts });

// Covers the frame with the background color, for the fade-out and fade-in.
const veil = (s, alpha) => {
  if (alpha <= 0) return;
  s.ctx.save();
  s.ctx.globalAlpha = alpha;
  s.ctx.fillStyle = BG;
  s.ctx.fillRect(0, 0, s.W, s.H);
  s.ctx.restore();
};

export default {
  hook(s) {
    dots(s);
    heading(s, 'Which file is current?', -1);
    ['travel_policy_v1.md', 'travel_policy_v2.md', 'travel_policy_v2_copy.md'].forEach((n, i) =>
      node(s, n, ['teal', 'purple', 'orange'][i], { x: 360 + i * 600, y: 380, w: 540, h: 150, size: 32, font: 'mono', icon: 'file-text', iconSize: 44, at: 0.3 + i * 0.5 }));
    node(s, 'travel_policy_v2.md\n"hotel limit is 180 USD"', 'blue', { x: 520, y: 720, w: 620, h: 180, size: 38, at: '#copies' });
    node(s, 'expense_guide.md\n"hotel limit is 220 USD"', 'pink', { x: 1400, y: 720, w: 620, h: 180, size: 38, at: 'contradict' });
    wire(s, [[830, 720], [1090, 720]], 'red', 'contradict', { dashed: true });
    s.icon('circle-x', { x: 960, y: 720, size: 70, color: 'red', bg: s.color('bg'), at: 'contradict', overlap: true });
  },
  intro(s) {
    dots(s);
    heading(s, 'docs-curator', -1);
    s.text('clean up a folder of documents', { y: 225, size: 44, color: 'muted', at: 0.4 });
    node(s, 'A skill: instructions your coding agent follows', 'purple', { x: 960, y: 370, w: 1120, h: 110, size: 40, maxWidth: 1080, at: 'skill' });
    node(s, 'Office · PDF · Markdown\ntext · JSON · CSV\nYAML · XML', 'blue', { id: 'in', x: 440, y: 640, w: 540, h: 260, size: 38, icon: 'files', iconSize: 48, at: '#types' });
    node(s, 'Deduplicated\nMarkdown tree', 'green', { id: 'out', x: 1480, y: 640, w: 520, h: 260, size: 44, icon: 'folder-tree', iconSize: 48, at: 'deduplicated' });
    link(s, [730, 640], [1200, 640], 'blue', { at: 'deduplicated' });
    node(s, 'Source folder: read only', 'orange', { x: 960, y: 920, w: 700, h: 100, size: 40, at: '#lock' });
  },
  phases(s) {
    dots(s);
    heading(s, 'Three phases', -1);
    const p = [['ANALYZE', 'a script lists\nand groups files', 'search', 'blue', '#analyze'], ['REVIEW', 'the agent judges\neach group', 'bot', 'purple', '#review'], ['APPLY', 'a script builds\nthe result', 'folder-check', 'green', '#apply']];
    p.forEach(([a, b, icon, c, at], i) => {
      const x = 360 + i * 600;
      node(s, a, c, { x, y: 480, w: 400, h: 210, size: 48, icon, iconSize: 60, at });
      s.text(b, { x, y: 690, size: 38, color: 'muted', at });
      if (i) link(s, [x - 390, 480], [x - 210, 480], c, { at });
    });
  },
  start(s) {
    dots(s);
    heading(s, 'Just ask', -1);
    s.text('"curate these docs"', { y: 270, size: 56, font: 'mono', color: 'blue', at: 'curate' });
    s.text('YOU NEED', { y: 410, size: 40, color: 'muted', at: '#needs' });
    [['uv', 'terminal', 'teal', 'uv'], ['heavy-file-ingestion skill', 'puzzle', 'purple', 'heavy-file-ingestion'], ['pdftotext (poppler), for PDFs', 'file-text', 'orange', 'pdftotext'], ['embedding model downloads on first use', 'download', 'green', '#model']].forEach(([label, icon, c, at], i) => {
      const y = 510 + i * 130;
      node(s, label, c, { x: 960, y, w: 1000, h: 100, size: 38, maxWidth: 960, at });
      s.icon(icon, { x: 520, y, size: 46, color: c, at, overlap: true });
    });
  },
  results(s) {
    dots(s);
    heading(s, 'What you get', -1);
    s.text('~/curated/<project-name>/', { y: 220, size: 40, font: 'mono', color: 'blue', at: 0.3 });
    s.code([
      'staging/                  # kept documents',
      '  policies/travel_policy_v2.md',
      '  finance/expense_guide.md',
      '  ...',
      '  _curated/CONFLICTS.md',
      '.docs-curator/',
      '  REPORT.md',
      '  dashboard.html',
    ].join('\n'), { y: 620, size: 40, w: 1500, title: 'demo run: 12 files, 9 kept', lang: 'sh', lineNumbers: false, reveal: 'none', at: 0.4, out: '#dash', highlight: [5], highlightAt: '#conflicts' });
    s.image('assets/dashboard.png', { y: 640, w: 1340, frame: 'browser', url: 'dashboard.html (offline)', at: '#dash', out: '#check' });
    if (s.t >= s.time('#check')) node(s, 'Check the findings.\nThey are not final decisions.', 'orange', { x: 960, y: 480, w: 900, h: 260, size: 48, icon: 'search-check', iconSize: 60, at: '#check' });
    if (s.t >= s.time('#scans')) node(s, 'Scanned pages cannot be read (no OCR)', 'pink', { x: 960, y: 780, w: 900, h: 160, size: 40, maxWidth: 860, icon: 'scan-text', iconSize: 48, at: '#scans' });
  },
  agent(s) {
    dots(s);
    heading(s, 'Why AI agents benefit', -1);
    node(s, 'Messy folder\ncopies and old facts', 'pink', { x: 380, y: 540, w: 520, h: 240, size: 40, icon: 'folder', iconSize: 52, at: 0.3 });
    node(s, 'Curated folder\ncleaner context', 'green', { x: 1000, y: 540, w: 480, h: 240, size: 40, icon: 'folder-check', iconSize: 52, at: '#less' });
    node(s, 'AI agent', 'purple', { x: 1600, y: 540, w: 340, h: 240, size: 42, icon: 'bot', iconSize: 56, at: '#less' });
    link(s, [660, 540], [740, 540], 'green', { at: '#less' });
    link(s, [1260, 540], [1410, 540], 'purple', { at: '#less' });
  },
  examples(s) {
    dots(s);
    heading(s, 'Examples from the demo', -1);
    const rows = [
      ['"How early do I book travel?"', 'v1: 7 days\nv2: 14 days', 'Reads v2: 14 days', 'blue', 0.3, '#old', 'curated'],
      ['"What is the hotel limit?"', '180 USD\n220 USD', 'Can report the conflict', 'orange', '#hotel', 'conflict', 'report'],
      ['Files for the agent to read', '12 in the source', '9 in staging', 'teal', '#dupes', '9', 'instead'],
    ];
    s.text('ASK', { x: 360, y: 240, size: 36, color: 'muted', at: 0.3 });
    s.text('SOURCE FOLDER', { x: 960, y: 240, size: 36, color: 'muted', at: 0.3 });
    s.text('CURATED', { x: 1560, y: 240, size: 36, color: 'muted', at: 0.3 });
    rows.forEach(([q, before, after, c, at, mid, end], i) => {
      const y = 380 + i * 230;
      node(s, q, c, { x: 360, y, w: 560, h: 150, size: 32, maxWidth: 530, at });
      node(s, before, 'pink', { x: 960, y, w: 400, h: 150, size: 36, at: i ? at : '#old' });
      node(s, after, 'green', { x: 1560, y, w: 500, h: 150, size: 36, maxWidth: 470, at: end });
      link(s, [1175, y], [1295, y], c, { at: end });
    });
  },
  notfor(s) {
    dots(s);
    heading(s, 'When to use it', -1);
    s.text('IS FOR', { x: 360, y: 260, size: 44, color: 'green', at: 0.3 });
    [['A large folder\nof documents', 'folder', 'large'], ['Duplicates and\nold revisions', 'copy', 'duplicates'], ['Conflicting facts', 'triangle-alert', 'conflicting']].forEach(([label, icon, at], i) =>
      node(s, label, 'green', { x: 360, y: 420 + i * 220, w: 500, h: 170, size: 38, icon, iconSize: 44, at }));
    s.text('NOT FOR', { x: 1320, y: 260, size: 44, color: 'pink', at: '#not' });
    [['A single file', 'heavy-file-ingestion', '#not'], ['Source code', 'code-graph', '#code'], ['Building a graph', 'graphify', '#graph']].forEach(([a, b, at], i) => {
      const y = 420 + i * 220;
      node(s, a, 'pink', { x: 960, y, w: 400, h: 120, size: 36, at });
      node(s, b, 'purple', { x: 1590, y, w: 500, h: 120, size: 32, font: 'mono', at });
      link(s, [1175, y], [1325, y], 'purple', { label: 'use', at });
    });
  },
  outro(s) {
    dots(s);
    heading(s, 'Try it', -1);
    node(s, '"which of these files are duplicates or outdated?"', 'blue', { x: 960, y: 400, w: 1500, h: 140, size: 40, font: 'mono', maxWidth: 1440, at: 'which' });
    node(s, '"curate these docs"', 'purple', { x: 560, y: 630, w: 620, h: 110, size: 38, font: 'mono', at: 1.2 });
    node(s, '"dedupe this folder"', 'teal', { x: 1360, y: 630, w: 620, h: 110, size: 38, font: 'mono', at: 1.2 });
    s.text('github.com/bkbatchelor/skills  ·  docs/docs-curator', { y: 880, size: 42, color: 'muted', at: 2 });
  },
  summary(s) {
    dots(s);
    heading(s, 'docs-curator', -1);
    node(s, 'A messy folder becomes a clean copy', 'green', { x: 960, y: 380, w: 1100, h: 130, size: 46, maxWidth: 1060, at: 0.3 });
    node(s, 'Disagreements are flagged', 'orange', { x: 960, y: 600, w: 1100, h: 130, size: 46, maxWidth: 1060, at: '#flags' });
    node(s, 'Your originals never change', 'blue', { x: 960, y: 820, w: 1100, h: 130, size: 46, maxWidth: 1060, at: '#safe' });
    veil(s, s.p(s.dur - 0.9, 0.8));
  },
  end(s) {
    dots(s);
    s.text('docs-curator', { y: 520, size: 180, font: 'display', at: 0, enter: 'none' });
    s.line([[710, 650], [1210, 650]], { color: 'purple', width: 12, at: 0, enter: 'none', sfx: false });
    veil(s, 1 - s.p(0.2, 1.2));
  },
};
