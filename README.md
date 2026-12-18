# ₿ Mempool Explorer

A local, read-only explorer for the mempool of **your own Bitcoin node**.
It lists every unconfirmed transaction live and shows everything inside each one.
A **Lab** page reads the raw hex field by field, counts every feature across the whole mempool and tells you how rare each transaction is.

*[Leggi in italiano ↓](#-italiano)*

![Transaction list](docs/list.png)

- **No charts, no third parties.** Everything comes from your node, through read-only RPC calls.
- **One Python file, no dependencies.** Python 3.8+ standard library only. Nothing to `pip install`.
- **English and Italian** interface (switch at the top right).
- Works on **Linux, macOS and Windows**, and on mainnet, testnet3, testnet4, signet and regtest.

## Features

**Mempool list**
- Every transaction in your mempool, updated every 3 seconds: fee rate, fee, vB, weight, bytes, total output, inputs, outputs, flags (RBF, OP_RETURN, version), rarity and waiting time.
- Sort by any column. Each column has its own filter: click the funnel next to its name. Active filters appear as chips you can remove.
- CSV export of exactly what you are looking at.

**Transaction view** (click a row)
- Fee, sizes, time, locktime and version.
- Inputs → outputs, with addresses and amounts. Amounts come from the UTXO set or from the parent transaction.
- Unconfirmed parents and children, ancestors and descendants.
- Rarity compared to the rest of the mempool, plus the raw hex.

![Transaction](docs/transaction.png)

**Lab**
- *Whole mempool*: for every part of a transaction, how many mempool transactions have each value and what it means. The parts covered are version, sequence, input type, sighash, signature length, low-S, keys, multisig, timelocks, Taproot depth, annex, inscriptions, output types, OP_RETURN protocols and more. Values that are possible but absent right now are listed with 0. Click any value to list the transactions that have it.
- *One transaction*: the raw hex coloured field by field, with a table of every field. It also shows a catalogue of everything a transaction can contain, labelled by source. Sources are **Hex** (written in the tx), **Formula** (computed exactly), **Shape** (recognised from the data), **Node** (asked to your node), **Policy** (your node's rules) and **Heuristic** (a guess). You can also paste the hex of any transaction, even a confirmed one.
- *Rarity*: each trait is worth −log₂(share of mempool txs that have it) bits. A transaction's score is the sum, shown as a percentile with tiers from Common to Legendary.

![Lab: census](docs/lab-census.png)
![Lab: hex](docs/lab-hex.png)

**Charts**
- *What kind of transactions*: every transaction is placed by its number of inputs and outputs. Labelled zones show single sends, consolidations, payments with change and batch payments. The colour marks CoinJoins and token/data transactions, or the fee rate. These classes are guesses from the shape of each transaction.
- *Amount and fee*: total moved against the fee rate, the fee in % of the amount or the fee in sat, with a median line. Click a dot to open the transaction.
- *Input and output types*: per transaction (a mix of types counts as a mix) or per single input/output, by detailed type or by address family (1…, 3…, bc1q…, bc1p…).
- *From which type to which type*: a matrix of input type → output type. Each transaction is worth 1, split fairly among its types.
- *Groups compared*: box plots of fee rate, amount, fee % or size, grouped by class, number of inputs or outputs, or input type.
- *Size*: what makes a transaction big, with selectable axes and the median vB per input of each input type.
- *Signatures*: sighash, signature length and signature type, by input type.

![Charts](docs/charts.png)

## Quick start

```bash
git clone https://github.com/giacoro/mempool-explorer.git
cd mempool-explorer
python3 mempool_explorer.py --demo     # try it with a fake mempool, no node needed
python3 mempool_explorer.py            # use your node
```

Then open <http://127.0.0.1:8080>.

On Windows use `py mempool_explorer.py` (or `python`). The browser opens by itself.

## Start it without a terminal

You need [Python 3](https://www.python.org/downloads/) (already there on Linux and macOS). Download the project: green **Code** button → **Download ZIP**, then unzip it.

**First start: double-click**
- **Windows:** `Start Mempool Explorer.bat`
- **macOS:** `Start Mempool Explorer.command`. If macOS refuses to open it, right-click → *Open*.
- **Linux:** `start-linux.sh`. Your file manager may ask whether to run it, or you may need to allow it to run as a program in its properties.

The page opens in your browser. Go to **Settings** (gear, top right) → *Start without a terminal* and tick:
- **Icon in the apps menu**: from now on, clicking it starts the explorer in the background and opens the page. If it is already running, the click just opens the page.
- **Start automatically at login**: it runs quietly in the background, and you just open the icon or `http://127.0.0.1:8080` when you want.

Your node settings are saved in your user folder (`~/.config/mempool-explorer/` on Linux, `~/Library/Application Support/Mempool Explorer/` on macOS, `%APPDATA%\Mempool Explorer\` on Windows). They stay there when you update the program.

The same from a terminal: `python3 mempool_explorer.py --install --autostart` (remove with `--uninstall`).

If you move the project folder, tick the boxes again so the icon points to the new place.

## Connecting your node

Your node must be **Bitcoin Core** (or a compatible fork) with the RPC server on. In `bitcoin.conf`:

```ini
server=1
```

The explorer needs two things: **where the RPC is** and **how to log in**. You can set them in any of these places. The first one that has a value wins:

1. **The web page** → *Settings* (gear, top right). You can test the connection, and saving writes `explorer.conf` (the easiest way).
2. **Command line options** (see below).
3. **Environment variables**: `MEMPOOL_EXPLORER_RPC_URL`, `_RPC_USER`, `_RPC_PASSWORD`, `_COOKIE`, `_DATADIR`, `_NETWORK`.
4. **`explorer.conf`**, either next to the script (copy `explorer.conf.example`) or in your user settings folder (see above).
5. **Automatic detection.** If you set nothing, it looks for the `.cookie` in the standard data directory and its network subfolders:

| OS | Default data directory |
|---|---|
| Linux | `~/.bitcoin` |
| macOS | `~/Library/Application Support/Bitcoin` |
| Windows | `%APPDATA%\Bitcoin` |

### Login: cookie or user/password

- **Cookie (default).** Bitcoin Core writes a `.cookie` file in its data directory every time it starts. If your node uses a custom data directory (for example, on an external disk), point to it:
  ```bash
  python3 mempool_explorer.py --datadir /path/to/bitcoin-data
  # or the file directly
  python3 mempool_explorer.py --cookie /path/to/bitcoin-data/.cookie
  ```
  The user running the explorer must be able to read that file.
- **rpcuser / rpcpassword.** If `bitcoin.conf` has `rpcuser=` and `rpcpassword=`, Bitcoin Core does **not** create the cookie. Use:
  ```bash
  python3 mempool_explorer.py --rpc-user alice --rpc-password 'secret'
  ```
  (`rpcauth=` users work the same way, with the plain password.)

### Other networks and remote nodes

```bash
python3 mempool_explorer.py --network testnet4      # port 48332, cookie in testnet4/
python3 mempool_explorer.py --network signet        # port 38332
python3 mempool_explorer.py --rpc-url http://192.168.1.20:8332/ --rpc-user alice --rpc-password '…'
```

For a node on another machine, that node needs `rpcbind=` and `rpcallowip=` for your address. Only do this on a network you trust: RPC is unencrypted.

### Do I need the path of `chainstate`, `blocks` or `mempool.dat`?

**No.** The explorer never reads the node's database files. It asks the running node through RPC, so it does not matter where `chainstate` or `blocks` live, even on another disk. The data directory is only used to find the `.cookie`.

## All options

```
--rpc-url URL         node RPC address (default http://127.0.0.1:8332/ for mainnet)
--rpc-user USER       rpcuser from bitcoin.conf (otherwise the .cookie is used)
--rpc-password PASS   rpcpassword from bitcoin.conf
--cookie PATH         path of the node's .cookie file
--datadir PATH        node data directory, used to find the .cookie
--network NET         main, test, testnet4, signet or regtest (default: detected)
--config PATH         settings file (default: explorer.conf next to the script if present,
                      otherwise in your user settings folder)
--no-browser          don't open the browser at start
--install [--autostart]  add an icon to the apps menu (and start at login), then exit
--uninstall           remove the icon and the start-at-login entry
--host ADDR           address to listen on (default 127.0.0.1 = only this computer)
--port N              web page port (default 8080)
--demo                fake mempool, no node needed
```

## Security and privacy

- **Read-only.** The explorer only calls `getrawmempool`, `getmempoolentry`, `getrawtransaction`, `gettxout`, `getmempoolinfo`, `getblockchaininfo` and `getnetworkinfo`. It cannot spend, sign, broadcast or change anything on your node, and it never touches your wallet.
- **Local by default.** The page listens on `127.0.0.1`. If you use `--host 0.0.0.0`, anyone who can reach the port sees your mempool and can change the connection settings. Do that only on a trusted network.
- **Settings changes are protected.** The page carries a random token, created at each start, that other websites open in your browser cannot read.
- **Your password stays on your computer.** It is stored only in `explorer.conf`, which is written with owner-only permissions and listed in `.gitignore`. Never commit it.
- **No outside requests.** The page loads the Inter and JetBrains Mono fonts from Google Fonts. If that is blocked or offline, it falls back to system fonts. Nothing else leaves your computer.

## Performance

At start the explorer analyses up to 10,000 new transactions every 2 seconds, so a full mempool takes a few seconds to load. Memory use is roughly 1–2 KB per transaction.

## FAQ

**"cannot read the cookie file"**: the node is not running, `server=1` is missing, the path is wrong, or you use rpcuser/rpcpassword (then no cookie exists).
**"RPC 401"**: wrong user or password, or the cookie belongs to a different node or network than the RPC address. The cookie is re-read on every call, so restarting the node is fine.
**"Connection refused"**: wrong port or network (`--network`), or the node is still starting.
**Fees look like 0**: some transactions really pay 0 (accepted by nodes with a low `-minrelaytxfee` or through `prioritisetransaction`).

## Support / Donazioni

If you find this useful, you can send a tip. Se ti è utile, puoi lasciare una donazione:

| ⚡ Lightning (BOLT12) | ₿ Bitcoin on-chain |
|:---:|:---:|
| <img src="ln_add.jpg" width="280"> | <img src="l1_add.jpg" width="280"> |

**⚡ Lightning:**
`lno1pgqppmsrse80qf0aara4slvcjxrvu6j2rp5ftmjy4yntlsmsutpkvkt6878syu5xkpfjeu6jerpgex2eedf5ymrjlshnvtpf23c37l2y3mahdn00qgp4kx0g0p8m925hvv45h253dvydzfvpf86vvc3lgh704djm75ka8wsqxdwyetyyljkjgg28vuc93ne007fqwn3yd22f36rymfgrvux5envzshwq84jwv2yq0y42jcyad9jr05srh60qxntfaa4yjeqtp0dhnnjxu77z3kq4xgzrth6unh0a7s3yx8hfy48xqqepzgt2jad7xrd08hknn4ms2tdzs7d0q9whjkwgk3c6scwck57hvmdydg463kzawqc6lag55dve7hkj53jq`

**On-chain:**
`bc1pyfz6hv0krdauc82jcagsupwmm4psr9jtx05mvkzfykq26xa8agvqlayhdv`

## License

MIT, see [LICENSE](LICENSE).

---

## 🇮🇹 Italiano

Un explorer locale e di sola lettura per la mempool del **tuo nodo Bitcoin**.
Mostra in tempo reale tutte le transazioni non confermate e tutto quello che c'è dentro ognuna.
Ha anche una pagina **Laboratorio**. Legge l'hex campo per campo, conta ogni caratteristica su tutta la mempool e dice quanto è rara ogni transazione.

- Nessun grafico e nessun servizio esterno: tutto arriva dal tuo nodo via RPC in sola lettura.
- Un solo file Python, nessuna dipendenza (Python 3.8+).
- Interfaccia in italiano e inglese (selettore in alto a destra).
- Funziona su Linux, macOS e Windows, su mainnet, testnet, signet e regtest.

### Avvio

```bash
python3 mempool_explorer.py --demo     # prova con una mempool finta
python3 mempool_explorer.py            # usa il tuo nodo
```

Il browser si apre da solo su <http://127.0.0.1:8080>. Le pagine sono tre: la lista della mempool, il Laboratorio e i Grafici (tipi di transazione, importo e fee, tipi di input e output, matrice da tipo a tipo, gruppi a confronto, dimensioni, firme).

### Avvio senza terminale

Serve [Python 3](https://www.python.org/downloads/), che su Linux e macOS c'è già. Scarica il progetto (**Code → Download ZIP**) ed estrailo.

1. **Primo avvio con doppio clic:**
   - **Windows:** `Start Mempool Explorer.bat`
   - **macOS:** `Start Mempool Explorer.command` (se macOS lo blocca: tasto destro → *Apri*)
   - **Linux:** `start-linux.sh`
2. Nella pagina apri **Impostazioni → Avvio senza terminale** e spunta:
   - **Icona nel menu delle app**: da allora basta cliccarla;
   - **Avvia automaticamente all'accensione**, se lo vuoi sempre attivo in background.

Le impostazioni del nodo restano salvate nella cartella utente e non si perdono quando aggiorni il programma.

### Collegare il nodo

Nel `bitcoin.conf` serve `server=1`. Poi hai due modi per autenticarti.

- **Cookie (predefinito):** il file `.cookie` viene cercato da solo nella cartella dati standard. Se il nodo usa una cartella diversa, per esempio su un disco esterno, passala così:
  ```bash
  python3 mempool_explorer.py --datadir /percorso/bitcoin-data
  ```
- **rpcuser / rpcpassword:** se nel `bitcoin.conf` li hai impostati, il cookie **non** viene creato. Usa:
  ```bash
  python3 mempool_explorer.py --rpc-user mario --rpc-password '…'
  ```

Puoi impostare tutto anche dalla pagina: *Impostazioni* (ingranaggio in alto a destra). Da lì provi la connessione e poi salvi in `explorer.conf`.

**Serve il percorso di `chainstate`, `blocks` o `mempool.dat`?** No. L'explorer non legge mai i file del nodo: chiede tutto al nodo acceso tramite RPC. La cartella dati serve solo per trovare il `.cookie`.

### Sicurezza

Usa solo chiamate RPC di lettura, quindi non può spendere, firmare, trasmettere o modificare niente. Per impostazione predefinita ascolta solo su `127.0.0.1`. La password resta in `explorer.conf` sul tuo computer: è nel `.gitignore`, non caricarla mai su GitHub.

Licenza MIT.
