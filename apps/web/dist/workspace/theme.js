// This script runs before the stylesheets. FastAPI inserts the account scope in <head>.
function userStorageKey(key) {
 const user = document.querySelector('meta[name="xemem-user"]')?.content;
 return user && key ? 'xemem.' + user + '.' + key : key;
}

(() => {
 const key = userStorageKey('theme');
 const root = document.documentElement;
 const normalize = value => value === 'dark' ? 'dark' : 'light';
 try { root.dataset.theme = normalize(localStorage.getItem(key)); }
 catch { root.dataset.theme = 'light'; }

 document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.getElementById('themeToggle');
  const choices = document.querySelectorAll('#themeChoices input');
  function sync() {
   const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
   toggle.title = 'Switch to ' + next + ' theme';
   toggle.setAttribute('aria-label', toggle.title);
   for (const choice of choices) choice.checked = choice.value === root.dataset.theme;
  }
  function apply(value, save = true) {
   const theme = normalize(value);
   if (root.dataset.theme === theme) return;
   root.dataset.theme = theme;
   sync();
   if (save) {
    try { localStorage.setItem(key, theme); } catch { /* Keep this tab usable. */ }
   }
   window.dispatchEvent(new Event('themechange'));
  }
  toggle.addEventListener('click', () => apply(root.dataset.theme === 'dark' ? 'light' : 'dark'));
  for (const choice of choices) choice.addEventListener('change', () => apply(choice.value));
  window.addEventListener('storage', e => {
   if (e.key === key || e.key === null) apply(e.newValue, false);
  });
  sync();
 });
})();

// Resolve CSS paints once per switch, never on each crosshair movement.
const canvasTheme = (() => {
 let cached;
 return function () {
  const mode = document.documentElement.dataset.theme;
  if (cached?.mode === mode) return cached;
  const css = getComputedStyle(document.documentElement);
  const paint = (name, light) => mode === 'dark' ? css.getPropertyValue('--' + name).trim() : light;
  cached = {
   mode, font: css.fontFamily,
   paper: paint('paper', '#fff'), ink: paint('ink', '#1b1b1d'),
   axis: paint('sub', '#646466'), grid: paint('plot-grid', '#ebebec'),
   up: paint('green', '#008774'), down: paint('red', '#d14a52'),
   cross: paint('crosshair', '#8c8c90'), last: paint('sub', '#555557'),
   heat: {
    paper: paint('paper', '#fbfcfe'), grid: paint('plot-grid', '#e8eef4'),
    price: paint('sub', '#536580'), date: paint('sub', '#5c6d85'),
    up: paint('green', '#cf8b05'), down: paint('red', '#182234'),
    halo: paint('paper', '#ffffffd9'), ink: paint('ink', '#1b2736'),
    rising: paint('green', '#c58208'), correct: paint('green', '#00886c'),
    incorrect: paint('red', '#d7475e'), cross: paint('crosshair', '#13203988'),
    label: paint('ink', '#162036')
   }
  };
  return cached;
 };
})();
