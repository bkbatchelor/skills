import { node, dots, heading, fadeOut, closing, row, stack, shots, madeUp } from './format.js';

// Replace the UPPERCASE words. Delete an optional scene here and in script.md together.
const NAME = 'SKILL-NAME';
const PHASE_TITLE = 'NUMBER phases';

export default {
  hook(s) {
    dots(s);
    heading(s, 'THE QUESTION?');
    row(s, [['PROBLEM ONE', 'pink', 'file-x', '#problem'], ['PROBLEM TWO', 'orange', 'copy', '#problem'], ['PROBLEM THREE', 'purple', 'trash-2', '#problem']]);
  },
  intro(s) {
    dots(s);
    heading(s, NAME);
    node(s, 'A skill: instructions your coding agent follows', 'purple', { x: 960, y: 300, w: 1120, h: 110, size: 40, maxWidth: 1080, at: 0.3 });
    row(s, [['INPUT', 'blue', 'files', '#what'], ['OUTPUT', 'green', 'file-text', '#what']], 580);
    node(s, 'WHAT IT NEVER DOES', 'orange', { x: 960, y: 880, w: 900, h: 110, size: 42, maxWidth: 860, at: '#promise' });
  },
  phases(s) {
    dots(s);
    heading(s, PHASE_TITLE);
    stack(s, [['1. PHASE', 'blue', '#one'], ['2. PHASE', 'purple', '#two'], ['3. PHASE', 'green', '#three']], 380, 220);
  },
  more(s) {
    dots(s);
    heading(s, PHASE_TITLE);
    stack(s, [['4. PHASE', 'orange', '#four'], ['5. PHASE', 'green', '#five']], 440, 240);
  },
  start(s) {
    dots(s);
    heading(s, 'Just ask');
    s.text('"EXAMPLE REQUEST"', { y: 270, size: 56, font: 'mono', color: 'blue', at: 0.3 });
    stack(s, [['Needs: REQUIREMENT ONE', 'teal', '#needs'], ['Needs: REQUIREMENT TWO', 'teal', '#needs'], ['KEY, COST AND DATA SENT', 'orange', '#key']], 480);
  },
  results(s) {
    dots(s);
    heading(s, 'What you get');
    // For real screenshots with made-up data, replace the stack below with:
    //   if (s.t < s.mark('check')) s.image('assets/wide.png', { x: 960, y: 590, h: 730, frame: 'card', at: 0.3 });
    //   else shots(s, { wideDark: 'wide-dark', wideLight: 'wide', phoneDark: 'phone-dark', phoneLight: 'phone' }, '#check');
    //   madeUp(s);
    stack(s, [['THE OUTPUT', 'blue', 0.3], ['MOST USEFUL PART', 'green', '#detail'], ['CHECK THIS YOURSELF', 'orange', '#check']]);
  },
  agent(s) {
    dots(s);
    heading(s, 'AI agents can use it too');
    row(s, [['ITEM ONE', 'blue', 'file-text', '#after'], ['ITEM TWO', 'orange', 'triangle-alert', '#after'], ['ITEM THREE', 'green', 'wrench', '#after']], 460);
    node(s, 'You choose what happens next', 'purple', { x: 960, y: 800, w: 800, h: 110, size: 42, at: '#after' });
  },
  examples(s) {
    dots(s);
    heading(s, 'Made-up examples');
    stack(s, [['EXAMPLE ONE', 'blue', 0.3], ['EXAMPLE TWO', 'orange', '#two']], 450, 240);
  },
  notfor(s) {
    dots(s);
    heading(s, 'Not for');
    stack(s, [['SITUATION', 'pink', 0.3], ['Use: OTHER TOOL', 'purple', '#instead']], 450, 240);
  },
  outro(s) {
    dots(s);
    heading(s, 'Try it');
    stack(s, [['"SECOND EXAMPLE REQUEST"', 'blue', 0.3], ['EXTRA REQUIREMENT', 'teal', 1.5]], 420);
    s.text('REPO-URL', { y: 820, size: 42, color: 'muted', at: 1 });
  },
  summary(s) {
    dots(s);
    heading(s, NAME);
    stack(s, [['FIRST THING', 'green', 0.3], ['SECOND THING', 'orange', '#second'], ['THE PROMISE', 'blue', '#third']], 380, 220);
    fadeOut(s);
  },
  end(s) {
    closing(s, NAME);
  },
};
