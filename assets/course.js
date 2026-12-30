'use strict';

const $ = id => document.getElementById(id);
const chapters = [...document.querySelectorAll('article[data-week]')];
const evidence = Object.fromEntries(chapters.map(chapter => [chapter.id, chapter.dataset.evidence]));
const ids = chapters.map(chapter => chapter.id);
const intensive = [...document.querySelectorAll('aside [data-route="intensive"] a[href^="#OBS"]')]
  .map(link => link.hash.slice(1));
const forms = chapters.map(chapter => $(chapter.id + '-progress'));
const compactMenu = matchMedia('(max-width:760px)');
const namespace = 'observability-learn:v1';
let state = {version: 1, order: 'full', lessons: {}};

function message(value) {
  $('status').textContent = value;
  $('status').hidden = !value;
}

function save() {
  try {
    localStorage.setItem(namespace, JSON.stringify(state));
    return true;
  } catch {
    message('Storage unavailable. Export your progress before closing this tab.');
    return false;
  }
}

function render() {
  let done = 0;
  for (const [i, id] of ids.entries()) {
    const entry = state.lessons[id] ?? {notes: '', complete: false, lab: 'pending'};
    const fields = forms[i].elements;
    fields.notes.value = entry.notes;
    fields.complete.checked = entry.complete;
    fields.lab.value = entry.lab;
    done += Number(entry.complete);
  }
  $('count').textContent = `${done}/${ids.length} chapters complete`;
  $('order').value = state.order;
  for (const nav of document.querySelectorAll('[data-route]')) nav.hidden = nav.dataset.route !== state.order;
  const task = nextTask(state.order === 'intensive' ? intensive : ids, state.lessons);
  $('resume').href = task.href;
  $('resume').textContent = task.label;
}

function route() {
  const target = $(location.hash.slice(1));
  const current = target?.closest('article') || (location.hash === '#main' ?
    document.querySelector('article:not([hidden])') : $('home'));
  for (const article of document.querySelectorAll('main > article')) article.hidden = article !== current;
  for (const link of document.querySelectorAll('aside a')) {
    if (link.hash === '#' + current.id) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
  if (compactMenu.matches) $('menu').open = false;
  const anchor = target && !target.closest('[hidden]') ? target : current;
  const focus = anchor.matches('article') ? anchor.querySelector('h1') : anchor;
  if (!focus.hasAttribute('tabindex')) focus.tabIndex = -1;
  focus.focus({preventScroll:true});
  requestAnimationFrame(() => {
    if (anchor.closest('[hidden]')) return;
    if (anchor.matches('article')) window.scrollTo(0, 0);
    else anchor.scrollIntoView({block: 'start'});
  });
}

try {
  const raw = localStorage.getItem(namespace);
  if (raw) state = parseProgress(raw, evidence);
} catch {
  message('Saved progress unavailable or invalid. A new in-memory tracker is ready.');
}
for (const [i, form] of forms.entries()) {
  form.hidden = false;
  chapters[i].querySelector('.record').hidden = false;
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('input', () => {
    const fields = form.elements;
    state.lessons[ids[i]] = {notes: fields.notes.value, complete: fields.complete.checked, lab: fields.lab.value};
    save();
    if (fields.notes !== document.activeElement) render();
  });
}
$('order-control').hidden = false;
$('order').onchange = event => { state.order = event.target.value; render(); save(); };
$('backup').hidden = false;
$('export').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(state, null, 2)], {type:'application/json'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'observability-progress.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};
$('import').onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (file.size > 1024 * 1024) throw new Error('Backup too large');
    const next = parseProgress(await file.text(), evidence);
    if (!confirm('Replace current progress with this backup?')) return;
    state = next;
    render();
    if (save()) message('Backup restored.');
  } catch {
    message('Invalid backup. Existing entries kept.');
  } finally {
    event.target.value = '';
  }
};
const root = document.documentElement;
const themeButtons = [...$('theme-control').querySelectorAll('button')];
function applyTheme(theme) {
  root.dataset.theme = theme;
  for (const button of themeButtons) {
    button.setAttribute('aria-pressed', String(button.dataset.setTheme === theme));
  }
}
let initialTheme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
try { initialTheme = localStorage.getItem(namespace + ':theme') ?? initialTheme; } catch {}
applyTheme(initialTheme === 'dark' ? 'dark' : 'light');
$('theme-control').hidden = false;
for (const button of themeButtons) {
  button.onclick = () => {
    const theme = button.dataset.setTheme;
    applyTheme(theme);
    try { localStorage.setItem(namespace + ':theme', theme); } catch {}
  };
}
addEventListener('hashchange', route);
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (link && link.hash === location.hash) {
    event.preventDefault();
    route();
  }
});
render();
if (location.hash) route();
else {
  $('home').hidden = false;
  document.querySelectorAll('main > article:not(#home)').forEach(article => article.hidden = true);
  if (compactMenu.matches) $('menu').open = false;
}
