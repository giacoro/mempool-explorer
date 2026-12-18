// Mempool Explorer — helpers shared by both pages: formatting, language switch, settings panel.
'use strict';
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const fmt = nf;
function rate(r) { if (r == null) return '–'; if (r === 0) return '0'; const a = Math.abs(r); return fmt(r, a < 0.1 ? 3 : a < 10 ? 2 : a < 100 ? 1 : 0); }
const btc = sat => sat == null ? '–' : fmt(sat / 1e8, 8);
function ago(ts) {
  const s = Date.now() / 1000 - ts;
  if (s < 60) return Math.max(0, Math.round(s)) + ' ' + t('sec');
  if (s < 3600) return Math.round(s / 60) + ' ' + t('min');
  if (s < 86400) return fmt(s / 3600, 1) + ' ' + t('hour');
  return fmt(s / 86400, 1) + ' ' + t('day');
}
const short = x => x.slice(0, 10) + '…' + x.slice(-8);
// rarity tiers, like loot in video games
function tierOf(p) { return p >= 99.9 ? 4 : p >= 99 ? 3 : p >= 90 ? 2 : p >= 50 ? 1 : 0; }
function tier(p) {
  if (p == null) return '<span class="tier t0">…</span>';
  const c = tierOf(p);
  return `<span class="tier t${c}" title="${esc(t('tier_title', {p: fmt(p, 1)}))}">${c === 4 ? '★ ' : ''}${t('tier' + c)} <small>${fmt(Math.floor(p), 0)}%</small></span>`;
}
async function getJSON(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' → ' + r.status); return r.json(); }
function copy(text, btn) { navigator.clipboard?.writeText(text); if (btn) { const o = btn.textContent; btn.textContent = t('copied'); setTimeout(() => btn.textContent = o, 1200); } }
const TOKEN = document.querySelector('meta[name="token"]')?.content || '';

// ------------------------------------------------------------------ header controls + settings
const CHROME_CSS = `
.chrome { display: inline-flex; gap: 8px; align-items: center; }
.chrome select { padding: 6px 8px; font-size: 13px; }
.gear { display: inline-flex; align-items: center; gap: 6px; }
.gear svg { width: 15px; height: 15px; }
.banner { display: none; align-items: center; gap: 12px; flex-wrap: wrap; background: var(--surface); border: 1px solid var(--warn); border-radius: 12px; padding: 10px 14px; margin-bottom: 14px; font-weight: 500; }
.banner.show { display: flex; }
.banner.demo { border-color: var(--accent); }
.modal-bg { position: fixed; inset: 0; background: rgba(13,20,33,.4); backdrop-filter: blur(2px); display: none; z-index: 30; align-items: flex-start; justify-content: center; overflow: auto; padding: 40px 12px; }
.modal-bg.open { display: flex; }
.modal { background: var(--surface); color: var(--text); border-radius: 18px; width: min(560px, 100%); padding: 22px 24px; box-shadow: 0 20px 50px rgba(13,20,33,.25); }
.modal h2 { margin: 0 0 6px; font-size: 19px; font-weight: 800; letter-spacing: -0.02em; }
.modal p.i { color: var(--muted); font-size: 13px; margin: 0 0 14px; }
.modal label.f { display: block; margin: 12px 0 0; font-size: 12.5px; font-weight: 600; }
.modal label.f input, .modal label.f select { display: block; width: 100%; margin-top: 4px; font-family: var(--mono); font-size: 12.5px; }
.modal .h { color: var(--muted); font-size: 11.5px; font-weight: 400; margin-top: 3px; }
.modal .seg { display: flex; gap: 6px; margin-top: 6px; }
.modal .seg button { font: inherit; font-size: 12.5px; border: 1px solid var(--border); background: var(--surface-2); color: var(--text); border-radius: 999px; padding: 5px 12px; cursor: pointer; }
.modal .seg button.on { background: var(--accent); border-color: var(--accent); color: #fff; }
.modal .row { display: grid; grid-template-columns: 1fr 1fr; gap: 0 12px; }
.modal .acts { display: flex; gap: 8px; justify-content: flex-end; margin-top: 18px; flex-wrap: wrap; }
.modal .res { margin-top: 12px; font-size: 13px; min-height: 18px; }
.modal .res.ok { color: var(--out); } .modal .res.ko { color: var(--bad); }
.modal label.chk { display: block; margin: 10px 0 0; font-size: 13px; cursor: pointer; }
.modal label.chk .h { margin-left: 24px; }
.modal .foot2 { margin-top: 12px; color: var(--muted); font-size: 11.5px; word-break: break-all; }
`;
const GEAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3h0a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8v0a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>';

function mountChrome(onConnected) {
  document.head.insertAdjacentHTML('beforeend', `<style>${CHROME_CSS}</style>`);
  document.documentElement.lang = LANG;
  $('chrome').innerHTML = `<span class="chrome">
      <select id="lang" aria-label="${t('language')}">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}"${k === LANG ? ' selected' : ''}>${v}</option>`).join('')}</select>
      <button class="btn gear" id="opensettings" title="${t('settings')}">${GEAR}${t('settings')}</button></span>`;
  $('lang').onchange = e => setLang(e.target.value);
  $('opensettings').onclick = openSettings;
  $('banner').addEventListener('click', e => { if (e.target.closest('[data-settings]')) openSettings(); });
  document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="setbg"><div class="modal" role="dialog" aria-modal="true" aria-labelledby="settitle">
    <h2 id="settitle">${t('set_title')}</h2><p class="i">${t('set_intro')}</p>
    <div style="font-size:12.5px;font-weight:600">${t('set_auth')}</div>
    <div class="seg" id="s_auth"><button data-v="cookie">${t('set_cookie')}</button><button data-v="password">${t('set_password')}</button></div>
    <div id="s_cookiebox">
      <label class="f">${t('set_datadir')}<input id="s_datadir" spellcheck="false"><div class="h">${t('set_datadir_h')}</div></label>
      <label class="f">${t('set_cookie_path')}<input id="s_cookie" spellcheck="false"><div class="h">${t('set_cookie_h')}</div></label>
    </div>
    <div id="s_passbox" class="row">
      <label class="f">${t('set_user')}<input id="s_user" spellcheck="false" autocomplete="off"></label>
      <label class="f">${t('set_pass')}<input id="s_pass" type="password" autocomplete="new-password"></label>
      <div class="h" style="grid-column:1/-1">${t('set_pass_h')}</div>
    </div>
    <div class="row">
      <label class="f">${t('set_network')}<select id="s_network"><option value="">${t('set_auto')}</option><option>main</option><option>testnet4</option><option>test</option><option>signet</option><option>regtest</option></select></label>
      <label class="f">${t('set_url')}<input id="s_url" spellcheck="false" placeholder="http://127.0.0.1:8332/"></label>
    </div>
    <div class="h" style="margin-top:3px">${t('set_url_h')}</div>
    <div class="h" style="margin-top:10px">${t('set_help')}</div>
    <div class="res" id="s_res"></div>
    <div class="acts"><button class="btn" id="s_close">${t('close')}</button><button class="btn" id="s_test">${t('set_test')}</button><button class="btn primary" id="s_save">${t('set_save')}</button></div>
    <div class="foot2" id="s_file"></div>
    <hr style="border:0;border-top:1px solid var(--line);margin:18px 0 14px">
    <h2 style="font-size:16px">${t('st_title')}</h2>
    <label class="chk"><input type="checkbox" id="st_menu"> <b>${t('st_menu')}</b><div class="h">${t('st_menu_h')}</div></label>
    <label class="chk"><input type="checkbox" id="st_auto"> <b>${t('st_auto')}</b><div class="h">${t('st_auto_h', {url: location.origin})}</div></label>
    <div class="acts" style="margin-top:10px;align-items:center"><span class="res" id="st_res" style="margin:0;flex:1"></span><button class="btn" id="st_apply">${t('st_apply')}</button></div>
    </div></div>`);
  $('s_auth').onclick = e => { const b = e.target.closest('button'); if (b) setAuth(b.dataset.v); };
  $('s_datadir').oninput = () => { $('s_cookie').value = ''; };
  $('s_network').onchange = () => { $('s_url').value = ''; if (AUTH === 'cookie') $('s_cookie').value = ''; };
  $('s_close').onclick = closeSettings;
  $('st_apply').onclick = applyInstall;
  $('setbg').onclick = e => { if (e.target.id === 'setbg') closeSettings(); };
  $('s_test').onclick = () => sendSettings(true);
  $('s_save').onclick = () => sendSettings(false);
  addEventListener('keydown', e => { if (e.key === 'Escape' && $('setbg').classList.contains('open')) { e.stopImmediatePropagation(); closeSettings(); } }, true);
  checkStatus(onConnected);
  setInterval(() => checkStatus(onConnected), 5000);
}
let AUTH = 'cookie', WAS_CONNECTED = null, STATUS = null;
function setAuth(v) {
  AUTH = v;
  $('s_auth').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  $('s_cookiebox').style.display = v === 'cookie' ? '' : 'none';
  $('s_passbox').style.display = v === 'password' ? '' : 'none';
}
async function openSettings() {
  $('setbg').classList.add('open'); $('s_res').textContent = ''; $('s_res').className = 'res';
  let s;
  try { s = await getJSON('/api/settings'); } catch (e) { $('s_res').textContent = t('server_down', {err: e.message}); return; }
  setAuth(s.auth);
  $('s_datadir').value = s.datadir || ''; $('s_cookie').value = s.cookie || ''; $('s_user').value = s.rpc_user || '';
  $('s_pass').value = s.rpc_password || ''; $('s_network').value = s.network && s.auth === 'password' ? s.network : (s.network || '');
  $('s_url').value = s.rpc_url && s.rpc_url !== 'demo' ? s.rpc_url : '';
  $('s_file').textContent = STATUS?.demo ? t('set_demo') : t('set_file', {f: s.config_file || ''});
  ['s_test', 's_save'].forEach(id => $(id).disabled = !!STATUS?.demo);
  ['st_apply', 'st_menu', 'st_auto'].forEach(id => $(id).disabled = !!STATUS?.demo);
  $('st_res').textContent = '';
  try { const i = await getJSON('/api/install'); $('st_menu').checked = i.menu; $('st_auto').checked = i.autostart; } catch (e) {}
  setTimeout(() => (AUTH === 'cookie' ? $('s_datadir') : $('s_user')).focus(), 30);
}
function closeSettings() { $('setbg').classList.remove('open'); }
async function sendSettings(test) {
  const body = {auth: AUTH, rpc_url: $('s_url').value, network: $('s_network').value};
  if (AUTH === 'cookie') Object.assign(body, {datadir: $('s_datadir').value, cookie: $('s_cookie').value});
  else Object.assign(body, {rpc_user: $('s_user').value, rpc_password: $('s_pass').value});
  $('s_res').className = 'res'; $('s_res').textContent = t('loading');
  let r;
  try {
    r = await (await fetch(test ? '/api/settings/test' : '/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Token': TOKEN}, body: JSON.stringify(body)})).json();
  } catch (e) { r = {ok: false, error: e.message}; }
  $('s_res').className = 'res ' + (r.ok ? 'ok' : 'ko');
  $('s_res').textContent = r.ok ? (test ? t('set_ok', {chain: r.chain, blocks: fmt(r.blocks)}) : t('set_saved')) : t('set_fail', {e: r.error});
  if (r.ok && !test) setTimeout(() => location.reload(), 900);
}
async function applyInstall() {
  $('st_res').className = 'res'; $('st_res').textContent = t('loading');
  let r;
  try {
    r = await (await fetch('/api/install', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Token': TOKEN},
                                            body: JSON.stringify({menu: $('st_menu').checked, autostart: $('st_auto').checked})})).json();
  } catch (e) { r = {ok: false, error: e.message}; }
  $('st_res').className = 'res ' + (r.ok ? 'ok' : 'ko');
  $('st_res').textContent = r.ok ? t('st_done') + (r.menu ? ' ' + t('st_where', {p: r.menu_path}) : '') : t('set_fail', {e: r.error});
}
async function checkStatus(onConnected) {
  try { STATUS = await getJSON('/api/status'); } catch (e) {
    $('banner').className = 'banner show'; $('banner').textContent = t('server_down', {err: e.message}); return;
  }
  const b = $('banner');
  if (STATUS.demo) { b.className = 'banner show demo'; b.textContent = t('demo_banner'); }
  else if (!STATUS.connected) {
    b.className = 'banner show';
    b.innerHTML = `<span>${esc(t('no_node', {err: STATUS.error || t('connecting')}))}</span><button class="btn primary" data-settings>${t('open_settings')}</button>`;
  } else b.className = 'banner';
  $('opensettings').title = t('set_node') + ': ' + (STATUS.connected ? t('set_status_ok', {chain: STATUS.chain, node: STATUS.node || ''}) : t('set_status_ko'));
  if (STATUS.connected && WAS_CONNECTED === false && onConnected) onConnected();
  WAS_CONNECTED = STATUS.connected;
}
