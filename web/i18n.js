// Mempool Explorer — interface strings and labels (English + Italian).
// The server sends language-neutral codes; everything people read is here.
// To add a language: copy the "en" blocks below, translate the strings, and add the code to LANGS.
'use strict';
const LANGS = {en: 'English', it: 'Italiano'};
let LANG = (() => {
  try { const s = localStorage.getItem('lang'); if (s && LANGS[s]) return s; } catch (e) {}
  return (navigator.language || 'en').toLowerCase().startsWith('it') ? 'it' : 'en';
})();
const LOC = LANG === 'it' ? 'it-IT' : 'en-US';
function setLang(l) { try { localStorage.setItem('lang', l); } catch (e) {} location.reload(); }

const STR = {
  en: {
    // common
    yes: 'yes', no: 'no', none: 'none', none_f: 'none', all: 'all', copy: 'copy', copied: 'Copied ✓', close: 'Close',
    remove: 'Remove', apply: 'Apply', from: 'from', to: 'to', loading: 'Loading…', mempool: 'Mempool', lab: 'Lab',
    tagline: 'Transactions waiting for the next block, straight from your node ⛏️',
    lab_link: 'Lab →', charts_link: 'Charts →', back_mempool: '← Back to the mempool', settings: 'Settings', language: 'Language',
    sec: 's', min: 'min', hour: 'h', day: 'd',
    tier0: 'Common', tier1: 'Uncommon', tier2: 'Rare', tier3: 'Epic', tier4: 'Legendary',
    tier_title: 'rarer than {p}% of the transactions in the mempool',
    connecting: 'connecting…', not_connected: 'not connected',
    no_node: 'Not connected to a Bitcoin node: {err}', open_settings: 'Open Settings',
    server_down: 'The explorer server is not answering: {err}', node_error: 'Error from the node: {err}',
    demo_banner: 'Demo mode: this is a fake mempool. Restart without --demo to see your own node.',
    // list
    search_ph: 'Search a txid (whole to open it, or a part to filter)', search: 'Search',
    c_feerate: 'Fee rate', c_fee: 'Fee (sat)', c_vsize: 'vB', c_weight: 'Weight (WU)', c_size: 'Bytes', c_amount: 'Total out (BTC)',
    c_in: 'Inputs', c_out: 'Outputs', c_flags: 'Flags', c_rarity: 'Rarity', c_wait: 'Waiting',
    f_feerate: 'Fee rate', f_fee: 'Fee', f_vsize: 'Virtual size', f_weight: 'Weight', f_size: 'Real size', f_amount: 'Total outputs',
    f_in: 'Number of inputs', f_out: 'Number of outputs', f_flags: 'Flags', f_rarity: 'Rarity', f_wait: 'Waiting for',
    u_bytes: 'bytes', u_percentile: 'percentile', u_minutes: 'minutes',
    p_common: 'common', p_1h: '> 1 hour', p_1d: '> 1 day',
    version: 'Version', filter: 'Filter', txid_part: 'part of the txid', txid_contains: '<b>txid</b> contains “{q}”', remove_all: 'Remove all',
    live: '{n} transactions · {mb} vMB · updated {t}', first_load: ' · {n} analysed (first load)',
    no_rows: 'No transactions with these filters', page: '{a}–{b} of {n}', rows: 'Rows', csv: 'Download CSV', pause: '⏸ Pause', resume: '▶ Resume',
    // drawer
    tx: 'Transaction', anatomy_link: 'Anatomy in the lab', copy_txid: 'Copy txid', back: 'Back', close_esc: 'Close (Esc)',
    loading_node: 'Loading from the node…', err: 'Error: {e}',
    invalid_txid: 'This is not a valid txid (64 hexadecimal characters).',
    gone: 'The transaction is no longer in the mempool: probably confirmed in a block, replaced (RBF) or evicted.',
    not_found: 'This transaction is not in your mempool. It may be confirmed already, replaced, or your node never saw it.',
    b_rbf: 'signals RBF', b_version: 'version {v}', b_parents: '{n} unconfirmed parent(s)', b_children: '{n} child(ren) in mempool',
    b_zero: 'zero fee', b_unbroadcast: 'not broadcast yet',
    s_fee: 'Fee', total_fee: 'Total fee', from_node: 'from the node', fee_div: 'fee ÷ vB', modified_fee: 'Modified fee',
    prioritise: 'prioritisetransaction on your node', fee_pct: 'Fee as % of amount', fee_note: 'inputs {a} − outputs {b} BTC',
    s_sizes: 'Sizes', vsize: 'Virtual size', weight: 'Weight', block_pct: '{p}% of a block', real_bytes: 'Real bytes',
    witness_of: 'of which witness {n} B', legacy_nowit: 'no witness (legacy)', in_out: 'Inputs → Outputs',
    s_time: 'Time', arrived: 'Arrived in your mempool', at_height: 'at height {h}', waiting_for: 'Waiting for', locktime: 'Locktime',
    s_io: 'Inputs and outputs', inputs_n: 'Inputs ({n})', outputs_n: 'Outputs ({n})', fee_miner: 'Fee to the miner',
    s_related: 'Related transactions in the mempool', ancestors: 'Ancestors (itself included)', descendants: 'Descendants (itself included)',
    parents: 'Parents', children: 'Children',
    s_rarity: 'Rarity compared to the mempool', rarity: 'Rarity', rarer_than: 'rarer than {p}% of {n} txs · rank {r}',
    share_of: '{p}% of txs ({n})', rarity_more: 'All traits and how it is computed, in the lab →',
    s_tech: 'Technical data', by_node: 'according to your node', raw_hex: 'Raw transaction (hex, {n} bytes)',
    no_prev: 'amount and address not available', from_unconf: 'from an unconfirmed tx', confs: '{n} confirmations',
    spends: 'Spends', value: 'Value', spent_output: 'Spent output', sequence: 'Sequence', witness: 'Witness',
    spent_mempool: 'already spent in mempool', type: 'Type', address: 'Address', spent_by: 'Spent by', unconfirmed: '(unconfirmed)',
    data: 'Data', bytes: 'bytes',
    // settings
    set_title: 'Connect your node', set_intro: 'The explorer talks to Bitcoin Core only through read-only RPC calls. It never reads chainstate, blocks or mempool.dat, so you don\'t need their path: only how to reach the RPC and how to log in.',
    set_auth: 'How to log in', set_cookie: 'Cookie file (default)', set_password: 'rpcuser / rpcpassword',
    set_datadir: 'Node data directory', set_datadir_h: 'The folder with bitcoin.conf (and the .cookie). Only used to find the cookie.',
    set_cookie_path: 'Cookie file', set_cookie_h: 'Leave empty to look for it in the data directory (and in testnet4/, signet/, regtest/).',
    set_network: 'Network', set_auto: 'detect', set_url: 'RPC address', set_url_h: 'Leave empty for the default port of the network (8332 mainnet).',
    set_user: 'rpcuser', set_pass: 'rpcpassword', set_pass_h: 'Kept only in the settings file on this computer.',
    set_test: 'Test connection', set_save: 'Save and connect', set_ok: 'Connected: {chain}, block {blocks}.', set_saved: 'Saved. Loading the mempool…',
    set_fail: 'Not working: {e}', set_file: 'Settings file: {f}', set_demo: 'Demo mode: settings are disabled.',
    set_help: 'Your bitcoin.conf needs server=1. With rpcuser/rpcpassword set there, the .cookie is not created: use the second option.',
    set_node: 'Node', set_status_ok: 'connected · {chain} · {node}', set_status_ko: 'not connected',
    st_title: 'Start without a terminal', st_menu: 'Icon in the apps menu', st_menu_h: 'Clicking it starts the explorer (in the background) and opens this page.',
    st_auto: 'Start automatically at login', st_auto_h: 'Runs quietly in the background: just open the icon or {url} in your browser.',
    st_apply: 'Apply', st_done: 'Done.', st_where: 'Icon: {p}',
  },
  it: {
    yes: 'sì', no: 'no', none: 'nessuno', none_f: 'nessuna', all: 'tutte', copy: 'copia', copied: 'Copiato ✓', close: 'Chiudi',
    remove: 'Rimuovi', apply: 'Applica', from: 'da', to: 'a', loading: 'Carico…', mempool: 'Mempool', lab: 'Laboratorio',
    tagline: 'Le transazioni in attesa del prossimo blocco, dal tuo nodo ⛏️',
    lab_link: 'Laboratorio →', charts_link: 'Grafici →', back_mempool: '← Torna alla mempool', settings: 'Impostazioni', language: 'Lingua',
    sec: 's', min: 'min', hour: 'h', day: 'g',
    tier0: 'Comune', tier1: 'Non comune', tier2: 'Rara', tier3: 'Epica', tier4: 'Leggendaria',
    tier_title: 'più rara del {p}% delle transazioni in mempool',
    connecting: 'connessione…', not_connected: 'non connesso',
    no_node: 'Non collegato a un nodo Bitcoin: {err}', open_settings: 'Apri Impostazioni',
    server_down: 'Il server dell\'explorer non risponde: {err}', node_error: 'Errore dal nodo: {err}',
    demo_banner: 'Modalità demo: questa è una mempool finta. Riavvia senza --demo per vedere il tuo nodo.',
    search_ph: 'Cerca un txid (intero per aprirlo, o una parte per filtrare)', search: 'Cerca',
    c_feerate: 'Fee rate', c_fee: 'Fee (sat)', c_vsize: 'vB', c_weight: 'Peso (WU)', c_size: 'Byte', c_amount: 'Output totali (BTC)',
    c_in: 'Input', c_out: 'Output', c_flags: 'Flag', c_rarity: 'Rarità', c_wait: 'In attesa',
    f_feerate: 'Fee rate', f_fee: 'Fee', f_vsize: 'Dimensione virtuale', f_weight: 'Peso', f_size: 'Dimensione reale', f_amount: 'Output totali',
    f_in: 'Numero di input', f_out: 'Numero di output', f_flags: 'Flag', f_rarity: 'Rarità', f_wait: 'In attesa da',
    u_bytes: 'byte', u_percentile: 'percentile', u_minutes: 'minuti',
    p_common: 'comuni', p_1h: '> 1 ora', p_1d: '> 1 giorno',
    version: 'Versione', filter: 'Filtra', txid_part: 'parte del txid', txid_contains: '<b>txid</b> contiene “{q}”', remove_all: 'Rimuovi tutti',
    live: '{n} transazioni · {mb} vMB · aggiornato {t}', first_load: ' · analizzate {n} (primo caricamento)',
    no_rows: 'Nessuna transazione con questi filtri', page: '{a}–{b} di {n}', rows: 'Righe', csv: 'Scarica CSV', pause: '⏸ Pausa', resume: '▶ Riprendi',
    tx: 'Transazione', anatomy_link: 'Anatomia nel laboratorio', copy_txid: 'Copia txid', back: 'Indietro', close_esc: 'Chiudi (Esc)',
    loading_node: 'Carico dal nodo…', err: 'Errore: {e}',
    invalid_txid: 'Questo non è un txid valido (64 caratteri esadecimali).',
    gone: 'La transazione non è più in mempool: probabilmente è stata confermata in un blocco, sostituita (RBF) o espulsa.',
    not_found: 'Questa transazione non è nella tua mempool. Può essere già confermata, sostituita, oppure il tuo nodo non l\'ha mai vista.',
    b_rbf: 'segnala RBF', b_version: 'versione {v}', b_parents: '{n} genitori non confermati', b_children: '{n} figli in mempool',
    b_zero: 'fee zero', b_unbroadcast: 'non ancora trasmessa',
    s_fee: 'Fee', total_fee: 'Fee totale', from_node: 'dal nodo', fee_div: 'fee ÷ vB', modified_fee: 'Fee modificata',
    prioritise: 'prioritisetransaction sul tuo nodo', fee_pct: 'Fee in % dell\'importo', fee_note: 'input {a} − output {b} BTC',
    s_sizes: 'Dimensioni', vsize: 'Dimensione virtuale', weight: 'Peso', block_pct: '{p}% di un blocco', real_bytes: 'Byte reali',
    witness_of: 'di cui witness {n} B', legacy_nowit: 'senza witness (legacy)', in_out: 'Input → Output',
    s_time: 'Tempo', arrived: 'Arrivata nella tua mempool', at_height: 'all\'altezza {h}', waiting_for: 'In attesa da', locktime: 'Locktime',
    s_io: 'Input e output', inputs_n: 'Input ({n})', outputs_n: 'Output ({n})', fee_miner: 'Fee al miner',
    s_related: 'Transazioni collegate in mempool', ancestors: 'Antenati (lei inclusa)', descendants: 'Discendenti (lei inclusa)',
    parents: 'Genitori', children: 'Figli',
    s_rarity: 'Rarità rispetto alla mempool', rarity: 'Rarità', rarer_than: 'più rara del {p}% delle {n} tx · posizione {r}',
    share_of: '{p}% delle tx ({n})', rarity_more: 'Tutti i tratti e come è calcolata, nel laboratorio →',
    s_tech: 'Dati tecnici', by_node: 'secondo il tuo nodo', raw_hex: 'Transazione grezza (hex, {n} byte)',
    no_prev: 'importo e indirizzo non disponibili', from_unconf: 'da una tx non confermata', confs: '{n} conferme',
    spends: 'Spende', value: 'Valore', spent_output: 'Output speso', sequence: 'Sequence', witness: 'Witness',
    spent_mempool: 'già spesa in mempool', type: 'Tipo', address: 'Indirizzo', spent_by: 'Spesa da', unconfirmed: '(non confermata)',
    data: 'Dati', bytes: 'byte',
    set_title: 'Collega il tuo nodo', set_intro: 'L\'explorer parla con Bitcoin Core solo con chiamate RPC di sola lettura. Non legge mai chainstate, blocchi o mempool.dat, quindi il loro percorso non serve: basta sapere come raggiungere l\'RPC e come autenticarsi.',
    set_auth: 'Come autenticarsi', set_cookie: 'File cookie (predefinito)', set_password: 'rpcuser / rpcpassword',
    set_datadir: 'Cartella dati del nodo', set_datadir_h: 'La cartella con bitcoin.conf (e il .cookie). Serve solo a trovare il cookie.',
    set_cookie_path: 'File cookie', set_cookie_h: 'Lascia vuoto per cercarlo nella cartella dati (e in testnet4/, signet/, regtest/).',
    set_network: 'Rete', set_auto: 'rileva', set_url: 'Indirizzo RPC', set_url_h: 'Lascia vuoto per la porta predefinita della rete (8332 mainnet).',
    set_user: 'rpcuser', set_pass: 'rpcpassword', set_pass_h: 'Salvata solo nel file di impostazioni su questo computer.',
    set_test: 'Prova connessione', set_save: 'Salva e collega', set_ok: 'Collegato: {chain}, blocco {blocks}.', set_saved: 'Salvato. Carico la mempool…',
    set_fail: 'Non funziona: {e}', set_file: 'File di impostazioni: {f}', set_demo: 'Modalità demo: impostazioni disattivate.',
    set_help: 'Nel bitcoin.conf serve server=1. Se lì hai rpcuser/rpcpassword, il .cookie non viene creato: usa la seconda opzione.',
    set_node: 'Nodo', set_status_ok: 'collegato · {chain} · {node}', set_status_ko: 'non collegato',
    st_title: 'Avvio senza terminale', st_menu: 'Icona nel menu delle app', st_menu_h: 'Cliccandola avvia l\'explorer (in background) e apre questa pagina.',
    st_auto: 'Avvia automaticamente all\'accensione', st_auto_h: 'Gira in silenzio in background: ti basta aprire l\'icona o {url} nel browser.',
    st_apply: 'Applica', st_done: 'Fatto.', st_where: 'Icona: {p}',
  },
};

function t(key, vars) {
  let s = (STR[LANG] && STR[LANG][key]) ?? STR.en[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split('{' + k + '}').join(v);
  return s;
}

// ------------------------------------------------------------------ labels for server codes
const LBL = {
  en: {
    out: {p2pkh: 'P2PKH', p2sh: 'P2SH', p2wpkh: 'P2WPKH', p2wsh: 'P2WSH', p2tr: 'Taproot', op_return: 'OP_RETURN', anchor: 'Anchor (P2A)',
          bare_multisig: 'Bare multisig', p2pk: 'P2PK', nonstandard: 'Other (non-standard)', witness_future: 'witness v{v} (future version)'},
    form: {p2pkh: 'P2PKH', p2sh: 'P2SH (redeem script)', p2sh_p2wpkh: 'P2SH-SegWit (nested P2WPKH)', p2sh_p2wsh: 'P2SH-SegWit (nested P2WSH)',
           p2wpkh: 'P2WPKH', p2wsh: 'P2WSH', tr_key: 'Taproot key path', tr_script: 'Taproot script path', empty: 'empty (e.g. P2A anchor)', other: 'P2PK / other'},
    seq: {final: '0xffffffff (final)', fffffffe: '0xfffffffe (locktime on, no RBF)', fffffffd: '0xfffffffd (signals RBF)', other_rbf: 'other value (signals RBF)',
          rel_blocks: 'relative timelock: {n} blocks (≈ {h} h)', rel_time: 'relative timelock: {n} × 512 s (≈ {h} h)', rel_blocks_any: 'relative timelock: N blocks', rel_time_any: 'relative timelock: N × 512 s'},
    note: {rbf: 'signals RBF', final: 'final', rel_blocks: 'relative timelock {n} blocks', rel_time: 'relative timelock {n} × 512 s'},
    lock: {none: '0 (no locktime)', height: 'block height', time: 'date (Unix timestamp)'},
    lockn: {none: 'none', height: 'block height', time: 'date'},
    lockh: {near_tip: 'close to the current height', other: 'other height'},
    locka: {active: 'active (at least one non-final sequence)', ignored: 'ignored (all sequences final)'},
    sighash_default: 'DEFAULT (like ALL, Taproot only)',
    pubkey: {compressed: 'compressed public key (33 bytes)', uncompressed: 'uncompressed public key (65 bytes)'},
    script: {checksigadd: 'CHECKSIGADD (Taproot multisig)', cltv: 'OP_CHECKLOCKTIMEVERIFY', csv: 'OP_CHECKSEQUENCEVERIFY', hashlock: 'hashlock', multisig: 'multisig {v}', multisig_any: 'multisig m-of-n'},
    depth: {0: '0 (a single leaf)', 1: '1 (up to 2 leaves)', 2: '2 (up to 4 leaves)', 3: '3 (up to 8 leaves)', more: '4 or more'},
    proto: {none: 'no OP_RETURN', unknown: 'no known protocol', runes: 'Runes (OP_13 → runestone)', omni: 'Omni Layer', stacks: 'Stacks',
            blockstack: 'Blockstack', thorchain: 'THORChain (memo)', ordinals: 'Ordinals'},
    present: 'present', empty: 'empty', low: 'low-S', high: 'high-S', unknown: 'unknown',
    item: {sig_ecdsa: 'ECDSA signature ({s})', sig_schnorr: 'Schnorr signature ({s})', pubkey: '{k} key', control: 'control block (depth {d})',
           tapscript: 'tapscript', witness_script: 'witness script', annex: 'annex', empty: 'empty', data: 'data'},
    keyk: {compressed: 'compressed', uncompressed: 'uncompressed'},
  },
  it: {
    out: {p2pkh: 'P2PKH', p2sh: 'P2SH', p2wpkh: 'P2WPKH', p2wsh: 'P2WSH', p2tr: 'Taproot', op_return: 'OP_RETURN', anchor: 'Anchor (P2A)',
          bare_multisig: 'Multisig nudo', p2pk: 'P2PK', nonstandard: 'Altro (non standard)', witness_future: 'witness v{v} (versione futura)'},
    form: {p2pkh: 'P2PKH', p2sh: 'P2SH (redeem script)', p2sh_p2wpkh: 'P2SH-SegWit (P2WPKH annidato)', p2sh_p2wsh: 'P2SH-SegWit (P2WSH annidato)',
           p2wpkh: 'P2WPKH', p2wsh: 'P2WSH', tr_key: 'Taproot key path', tr_script: 'Taproot script path', empty: 'vuoto (es. anchor P2A)', other: 'P2PK / altro'},
    seq: {final: '0xffffffff (finale)', fffffffe: '0xfffffffe (locktime attivo, niente RBF)', fffffffd: '0xfffffffd (segnala RBF)', other_rbf: 'altro valore (segnala RBF)',
          rel_blocks: 'timelock relativo: {n} blocchi (≈ {h} ore)', rel_time: 'timelock relativo: {n} × 512 s (≈ {h} ore)', rel_blocks_any: 'timelock relativo: N blocchi', rel_time_any: 'timelock relativo: N × 512 s'},
    note: {rbf: 'segnala RBF', final: 'finale', rel_blocks: 'timelock relativo {n} blocchi', rel_time: 'timelock relativo {n} × 512 s'},
    lock: {none: '0 (nessun locktime)', height: 'altezza di blocco', time: 'data (timestamp Unix)'},
    lockn: {none: 'nessuno', height: 'altezza di blocco', time: 'data'},
    lockh: {near_tip: 'vicina all\'altezza attuale', other: 'altra altezza'},
    locka: {active: 'attivo (almeno un sequence non finale)', ignored: 'ignorato (tutti i sequence finali)'},
    sighash_default: 'DEFAULT (come ALL, solo Taproot)',
    pubkey: {compressed: 'chiave pubblica compressa (33 byte)', uncompressed: 'chiave pubblica non compressa (65 byte)'},
    script: {checksigadd: 'CHECKSIGADD (multisig Taproot)', cltv: 'OP_CHECKLOCKTIMEVERIFY', csv: 'OP_CHECKSEQUENCEVERIFY', hashlock: 'hashlock', multisig: 'multisig {v}', multisig_any: 'multisig m-di-n'},
    depth: {0: '0 (una sola foglia)', 1: '1 (fino a 2 foglie)', 2: '2 (fino a 4 foglie)', 3: '3 (fino a 8 foglie)', more: '4 o più'},
    proto: {none: 'nessun OP_RETURN', unknown: 'nessun protocollo riconosciuto', runes: 'Runes (OP_13 → runestone)', omni: 'Omni Layer', stacks: 'Stacks',
            blockstack: 'Blockstack', thorchain: 'THORChain (memo)', ordinals: 'Ordinals'},
    present: 'presente', empty: 'vuoto', low: 'low-S', high: 'high-S', unknown: 'sconosciuto',
    item: {sig_ecdsa: 'firma ECDSA ({s})', sig_schnorr: 'firma Schnorr ({s})', pubkey: 'chiave {k}', control: 'control block (profondità {d})',
           tapscript: 'tapscript', witness_script: 'witness script', annex: 'annex', empty: 'vuoto', data: 'dati'},
    keyk: {compressed: 'compressa', uncompressed: 'non compressa'},
  },
};
const lb = () => LBL[LANG] || LBL.en;
const fill = (s, v) => { for (const [k, x] of Object.entries(v || {})) s = s.split('{' + k + '}').join(x); return s; };
const nf = (n, d = 0) => n == null || isNaN(n) ? '–' : Number(n).toLocaleString(LOC, {minimumFractionDigits: d, maximumFractionDigits: d});

function outLabel(c) {
  if (!c) return '–';
  if (c.startsWith('witness_v')) return fill(lb().out.witness_future, {v: c.slice(9)});
  return lb().out[c] || c;
}
const formLabel = c => lb().form[c] || c || '–';
const sighashLabel = s => s === 'DEFAULT' ? lb().sighash_default : s;
function seqValueLabel(v) {
  const m = /^rel_(blocks|time):(\d+)$/.exec(v);
  if (m) { const n = +m[2], h = m[1] === 'blocks' ? n * 10 / 60 : n * 512 / 3600; return fill(lb().seq['rel_' + m[1]], {n: nf(n), h: nf(h, h < 10 ? 1 : 0)}); }
  return lb().seq[v] || v;
}
function notesLabel(notes) {
  return (notes || []).map(n => { const [k, v] = n.split(':'); return fill(lb().note[k] || k, {n: v}); }).join(' · ');
}
function itemLabel(it) {
  const L = lb().item;
  if (it.t === 'sig_ecdsa' || it.t === 'sig_schnorr') return fill(L[it.t], {s: sighashLabel(it.sighash)});
  if (it.t === 'pubkey') return fill(L.pubkey, {k: lb().keyk[it.kind] || it.kind});
  if (it.t === 'control') return fill(L.control, {d: it.depth});
  return L[it.t] || it.t;
}
const BUCKET_FMT = {
  size: v => v.startsWith('<') ? '< ' + nf(+v.slice(1)) + ' vB' : v.startsWith('>=') ? '≥ ' + nf(+v.slice(2)) + ' vB' : v.split('-').map(x => nf(+x)).join('–') + ' vB',
  output_value: v => {
    const sat = {'0': [0], '1-545': [1, 545], '546-999': [546, 999], '1k-10k': [1000, 9999], '10k-100k': [10000, 99999]}[v];
    if (sat) return sat.map(x => nf(x)).join('–') + (v === '0' ? '' : ' sat');
    const b = {'0.001-0.01': [0.001, 0.01], '0.01-0.1': [0.01, 0.1], '0.1-1': [0.1, 1], '1-10': [1, 10]}[v];
    if (b) return b.map(x => x.toLocaleString(LOC, {maximumFractionDigits: 3})).join('–') + ' BTC';
    return v === '>=10' ? '≥ 10 BTC' : v;
  },
  op_return_bytes: v => v === '0' ? '0 ' + t('bytes') : v.startsWith('>') ? '> ' + nf(+v.slice(1)) + ' ' + t('bytes') : v.split('-').map(x => nf(+x)).join('–') + ' ' + t('bytes'),
};

// value of a census trait (category code + value code) → readable text
function valLabel(cat, v) {
  const L = lb();
  switch (cat) {
    case 'segwit': case 'rbf': return t(v);
    case 'n_input': case 'n_output': return v.replace('-', '–');
    case 'size': case 'output_value': case 'op_return_bytes': return BUCKET_FMT[cat](v);
    case 'locktime': return L.lock[v] || v;
    case 'locktime_height': return L.lockh[v] || v;
    case 'locktime_active': return L.locka[v] || v;
    case 'sequence': return seqValueLabel(v);
    case 'input_form': return formLabel(v);
    case 'scriptsig': case 'annex': return L[v] || v;
    case 'sig_kind': return v;
    case 'sighash': return sighashLabel(v);
    case 'sig_len': { const [k, n] = v.split(':'); return `${n} ${t('bytes')} (${k})`; }
    case 'low_s': return L[v] || v;
    case 'pubkey': return L.pubkey[v] || v;
    case 'script': return v.startsWith('multisig:') ? fill(L.script.multisig, {v: v.slice(9).replace('-of-', LANG === 'it' ? '-di-' : '-of-')}) : L.script[v] || v;
    case 'taproot_depth': return +v >= 4 ? v : L.depth[v] || v;
    case 'inscription': return v === 'unknown' ? L.unknown : v;
    case 'output_type': return outLabel(v);
    case 'op_return': return L.proto[v] || v;
    default: return v;
  }
}

// ------------------------------------------------------------------ hex segments (lab)
const SEG = {
  en: {
    version: ['Version', 'version {v}'], marker: ['SegWit marker', '00: the transaction has a witness'], flag: ['SegWit flag', '01'],
    n_in: ['Number of inputs', '{n} inputs'], in_txid: ['Input #{k}: txid spent', '{txid} (written in reverse byte order)'],
    in_vout: ['Input #{k}: output index', 'output #{n} of that transaction'], in_ss_len: ['Input #{k}: scriptSig length', '{n} bytes'],
    in_ss: ['Input #{k}: scriptSig', '{asm}'], in_seq: ['Input #{k}: sequence', '{hex} {notes}'],
    n_out: ['Number of outputs', '{n} outputs'], out_value: ['Output #{k}: amount', '{sat} sat'], out_spk_len: ['Output #{k}: script length', '{n} bytes'],
    out_spk: ['Output #{k}: scriptPubKey', '{type} {addr}'], wit_count: ['Witness of input #{k}: number of items', '{n} items'],
    wit_len: ['Witness #{k}, item {j}: length', '{n} bytes'], wit_item: ['Witness #{k}, item {j}', '{item}, {bytes} bytes'],
    locktime: ['Locktime', '{v} → {kind}'],
  },
  it: {
    version: ['Versione', 'versione {v}'], marker: ['Marker SegWit', '00: la transazione ha il witness'], flag: ['Flag SegWit', '01'],
    n_in: ['Numero di input', '{n} input'], in_txid: ['Input #{k}: txid speso', '{txid} (scritto con i byte al contrario)'],
    in_vout: ['Input #{k}: indice dell\'output', 'output #{n} di quella transazione'], in_ss_len: ['Input #{k}: lunghezza scriptSig', '{n} byte'],
    in_ss: ['Input #{k}: scriptSig', '{asm}'], in_seq: ['Input #{k}: sequence', '{hex} {notes}'],
    n_out: ['Numero di output', '{n} output'], out_value: ['Output #{k}: importo', '{sat} sat'], out_spk_len: ['Output #{k}: lunghezza script', '{n} byte'],
    out_spk: ['Output #{k}: scriptPubKey', '{type} {addr}'], wit_count: ['Witness dell\'input #{k}: numero di elementi', '{n} elementi'],
    wit_len: ['Witness #{k}, elemento {j}: lunghezza', '{n} byte'], wit_item: ['Witness #{k}, elemento {j}', '{item}, {bytes} byte'],
    locktime: ['Locktime', '{v} → {kind}'],
  },
};
function segLabel(code, a) {
  const [l, n] = (SEG[LANG] || SEG.en)[code] || [code, ''];
  const v = {...a};
  if (code === 'in_seq') v.notes = a.notes && a.notes.length ? '· ' + notesLabel(a.notes) : '';
  if (code === 'out_spk') { v.type = outLabel(a.type); v.addr = a.addr ? '· ' + a.addr : ''; }
  if (code === 'out_value') v.sat = nf(a.sat);
  if (code === 'wit_item') v.item = itemLabel(a.item);
  if (code === 'locktime') v.kind = lb().lockn[a.kind];
  return [fill(l, v), fill(n, v)];
}

// ------------------------------------------------------------------ census category names
const CATS = {
  en: {version: 'Version', segwit: 'SegWit', n_input: 'Number of inputs', n_output: 'Number of outputs', size: 'Size (vB)',
       locktime: 'Locktime', locktime_height: 'Locktime at block height', locktime_active: 'Does the locktime count?', sequence: 'Sequence', rbf: 'Signals RBF',
       input_form: 'Input type (from its shape)', scriptsig: 'scriptSig', witness_items: 'Items in each input\'s witness', sig_kind: 'Signature type',
       sighash: 'Sighash', sig_len: 'Signature length', low_s: 'Low-S (ECDSA only)', pubkey: 'Public keys', script: 'Special scripts',
       taproot_depth: 'Taproot tree depth', annex: 'Annex', inscription: 'Inscription (Ordinals)', output_type: 'Output type',
       output_value: 'Output amounts', op_return: 'OP_RETURN and protocols', op_return_bytes: 'OP_RETURN data size'},
  it: {version: 'Versione', segwit: 'SegWit', n_input: 'Numero di input', n_output: 'Numero di output', size: 'Dimensione (vB)',
       locktime: 'Locktime', locktime_height: 'Locktime ad altezza di blocco', locktime_active: 'Il locktime conta davvero?', sequence: 'Sequence', rbf: 'Segnala RBF',
       input_form: 'Tipo di input (dalla forma)', scriptsig: 'scriptSig', witness_items: 'Quanti pezzi ha il witness di ogni input', sig_kind: 'Tipo di firma',
       sighash: 'Sighash', sig_len: 'Lunghezza della firma', low_s: 'Low-S (solo ECDSA)', pubkey: 'Chiavi pubbliche', script: 'Script particolari',
       taproot_depth: 'Profondità dell\'albero Taproot', annex: 'Annex', inscription: 'Inscription (Ordinals)', output_type: 'Tipo di output',
       output_value: 'Importo degli output', op_return: 'OP_RETURN e protocolli', op_return_bytes: 'Dimensione dei dati OP_RETURN'},
};
const catTitle = c => (CATS[LANG] || CATS.en)[c] || c;
