#!/usr/bin/env python3
"""
Mempool Explorer — a local, read-only explorer for the mempool of YOUR Bitcoin node.

* Lists every unconfirmed transaction in real time; click one to see everything in it.
* "Lab": a field-by-field view of the raw hex, a census of the whole mempool and rarity scores.
* Talks to Bitcoin Core only through read-only RPC calls. Python 3.8+ standard library only.

Quick start:
    python3 mempool_explorer.py                 # finds your node's .cookie automatically
    python3 mempool_explorer.py --demo          # fake mempool, no node needed
then open http://127.0.0.1:8080

Connection settings (first match wins): command line > environment variables >
config file (explorer.conf) > automatic detection. They can also be changed from the web page.
Run with --help for all options. MIT licensed.
"""
import argparse
import base64
import bisect
import configparser
import gzip
import hashlib
import json
import math
import os
import platform
import random
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from xml.sax.saxutils import escape as xml_escape

__version__ = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
DEFAULT_PORTS = {"main": 8332, "test": 18332, "testnet4": 48332, "signet": 38332, "regtest": 18443}
COOKIE_SUBDIR = {"main": "", "test": "testnet3", "testnet4": "testnet4", "signet": "signet", "regtest": "regtest"}
NET = {"hrp": "bc", "p2pkh": 0, "p2sh": 5}

# Output types (language-neutral codes; the web page translates them)
OUT_CODES = ["p2pkh", "p2sh", "p2wpkh", "p2wsh", "p2tr", "op_return", "anchor", "bare_multisig", "p2pk", "nonstandard"]
SIGHASH = {0x00: "DEFAULT", 0x01: "ALL", 0x02: "NONE", 0x03: "SINGLE",
           0x81: "ALL|ANYONECANPAY", 0x82: "NONE|ANYONECANPAY", 0x83: "SINGLE|ANYONECANPAY"}
SECP_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


# ================================================================ addresses
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BECH = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def base58check(ver, payload):
    data = bytes([ver]) + payload
    data += hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    n, s = int.from_bytes(data, "big"), ""
    while n:
        n, r = divmod(n, 58)
        s = B58[r] + s
    return "1" * (len(data) - len(data.lstrip(b"\0"))) + s


def _polymod(values):
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        b = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i in range(5):
            chk ^= gen[i] if (b >> i) & 1 else 0
    return chk


def segwit_address(hrp, ver, prog):
    acc = bits = 0
    data = [ver]
    for v in prog:
        acc = (acc << 8) | v
        bits += 8
        while bits >= 5:
            bits -= 5
            data.append((acc >> bits) & 31)
    if bits:
        data.append((acc << (5 - bits)) & 31)
    const = 1 if ver == 0 else 0x2BC830A3          # bech32 / bech32m
    pm = _polymod([ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp] + data + [0] * 6) ^ const
    return hrp + "1" + "".join(BECH[d] for d in data + [(pm >> 5 * (5 - i)) & 31 for i in range(6)])


# ================================================================ scripts
def read_varint(b, i):
    n = b[i]
    if n < 0xFD:
        return n, i + 1
    if n == 0xFD:
        return int.from_bytes(b[i + 1:i + 3], "little"), i + 3
    if n == 0xFE:
        return int.from_bytes(b[i + 1:i + 5], "little"), i + 5
    return int.from_bytes(b[i + 1:i + 9], "little"), i + 9


def iter_ops(s):
    """Yield (opcode, pushed data or None). Stops quietly on malformed scripts."""
    i, n = 0, len(s)
    while i < n:
        op = s[i]
        i += 1
        if op <= 0x4E:
            if op < 0x4C:
                ln = op
            elif op == 0x4C:
                if i >= n:
                    return
                ln, i = s[i], i + 1
            elif op == 0x4D:
                ln, i = int.from_bytes(s[i:i + 2], "little"), i + 2
            else:
                ln, i = int.from_bytes(s[i:i + 4], "little"), i + 4
            if i + ln > n:
                return
            yield op, s[i:i + ln]
            i += ln
        else:
            yield op, None


OPNAMES = {0x00: "OP_0", 0x4F: "OP_1NEGATE", 0x61: "OP_NOP", 0x63: "OP_IF", 0x64: "OP_NOTIF", 0x67: "OP_ELSE",
           0x68: "OP_ENDIF", 0x69: "OP_VERIFY", 0x6A: "OP_RETURN", 0x75: "OP_DROP", 0x76: "OP_DUP",
           0x82: "OP_SIZE", 0x87: "OP_EQUAL", 0x88: "OP_EQUALVERIFY", 0xA6: "OP_RIPEMD160", 0xA8: "OP_SHA256",
           0xA9: "OP_HASH160", 0xAA: "OP_HASH256", 0xAC: "OP_CHECKSIG", 0xAD: "OP_CHECKSIGVERIFY",
           0xAE: "OP_CHECKMULTISIG", 0xAF: "OP_CHECKMULTISIGVERIFY", 0xB1: "OP_CHECKLOCKTIMEVERIFY",
           0xB2: "OP_CHECKSEQUENCEVERIFY", 0xBA: "OP_CHECKSIGADD", 0x7C: "OP_SWAP", 0x7E: "OP_CAT",
           0x9A: "OP_BOOLAND", 0x9C: "OP_NUMEQUAL", 0x9D: "OP_NUMEQUALVERIFY", 0xA0: "OP_GREATERTHAN"}


def script_asm(s, limit=4000):
    out = []
    for op, d in iter_ops(s):
        if d is not None and op != 0:
            out.append(d.hex() if len(d) <= 80 else f"{d[:40].hex()}…<{len(d)} bytes>")
        elif 0x51 <= op <= 0x60:
            out.append(f"OP_{op - 0x50}")
        else:
            out.append(OPNAMES.get(op, f"OP_0x{op:02x}"))
        if sum(len(x) for x in out) > limit:
            out.append("…")
            break
    return " ".join(out)


def script_sigops(sc, accurate):
    n, last = 0, None
    for op, _ in iter_ops(sc):
        if op in (0xAC, 0xAD):
            n += 1
        elif op in (0xAE, 0xAF):
            n += (last - 0x50) if accurate and last is not None and 0x51 <= last <= 0x60 else 20
        last = op
    return n


def out_type(spk):
    """Index into OUT_CODES, decided by the exact shape of the script."""
    n = len(spk)
    if n == 25 and spk[:3] == b"\x76\xa9\x14" and spk[23:] == b"\x88\xac":
        return 0
    if n == 23 and spk[:2] == b"\xa9\x14" and spk[22] == 0x87:
        return 1
    if n == 22 and spk[:2] == b"\x00\x14":
        return 2
    if n == 34 and spk[:2] == b"\x00\x20":
        return 3
    if n == 34 and spk[:2] == b"\x51\x20":
        return 4
    if n >= 1 and spk[0] == 0x6A:
        return 5
    if spk == b"\x51\x02\x4e\x73":
        return 6
    if n >= 3 and spk[-1] == 0xAE and 0x51 <= spk[0] <= 0x60:
        return 7
    if ((n == 35 and spk[0] == 0x21) or (n == 67 and spk[0] == 0x41)) and spk[-1] == 0xAC:
        return 8
    return 9


def out_code(spk):
    t = out_type(spk)
    if t == 9 and 4 <= len(spk) <= 42 and 0x52 <= spk[0] <= 0x60 and spk[1] == len(spk) - 2:
        return f"witness_v{spk[0] - 0x50}"
    return OUT_CODES[t]


def address_of(spk):
    t = out_type(spk)
    if t == 0:
        return base58check(NET["p2pkh"], spk[3:23])
    if t == 1:
        return base58check(NET["p2sh"], spk[2:22])
    if t in (2, 3):
        return segwit_address(NET["hrp"], 0, spk[2:])
    if t in (4, 6):
        return segwit_address(NET["hrp"], 1, spk[2:])
    if t == 9 and 4 <= len(spk) <= 42 and 0x52 <= spk[0] <= 0x60 and spk[1] == len(spk) - 2:
        return segwit_address(NET["hrp"], spk[0] - 0x50, spk[2:])
    return None


def printable(b):
    try:
        s = b.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return s if s and all(c.isprintable() or c in "\n\r\t" for c in s) else None


def sequence_notes(seq, version):
    """Codes: rbf, final, rel_blocks:N, rel_time:N (N × 512 s)."""
    notes = []
    if seq < 0xFFFFFFFE:
        notes.append("rbf")
    if seq == 0xFFFFFFFF:
        notes.append("final")
    if version >= 2 and not seq & (1 << 31):
        notes.append(f"rel_time:{seq & 0xFFFF}" if seq & (1 << 22) else f"rel_blocks:{seq & 0xFFFF}")
    return notes


def locktime_kind(lt):
    return "none" if lt == 0 else "height" if lt < 500_000_000 else "time"


# ================================================================ raw transaction
def parse_tx(hexstr, full=False):
    """Read the raw transaction field by field."""
    b = bytes.fromhex(hexstr)
    size = len(b)
    version = int.from_bytes(b[0:4], "little")
    segwit = size > 6 and b[4] == 0 and b[5] != 0
    i = 6 if segwit else 4
    body_start = i
    nin, i = read_varint(b, i)
    vin = []
    for _ in range(nin):
        prev = b[i:i + 32][::-1].hex()
        n = int.from_bytes(b[i + 32:i + 36], "little")
        i += 36
        ln, i = read_varint(b, i)
        ss = b[i:i + ln]
        i += ln
        seq = int.from_bytes(b[i:i + 4], "little")
        i += 4
        vin.append({"txid": prev, "vout": n, "script_sig": ss, "sequence": seq, "witness": []})
    nout, i = read_varint(b, i)
    vout = []
    for k in range(nout):
        v = int.from_bytes(b[i:i + 8], "little")
        i += 8
        ln, i = read_varint(b, i)
        spk = b[i:i + ln]
        vout.append({"n": k, "value": v, "spk": spk, "type": out_type(spk)})
        i += ln
    body_end = i
    wit_len = 0
    if segwit:
        for inp in vin:
            cnt, i = read_varint(b, i)
            for _ in range(cnt):
                ln, i = read_varint(b, i)
                inp["witness"].append(b[i:i + ln])
                i += ln
        wit_len = i - body_end + 2
    locktime = int.from_bytes(b[i:i + 4], "little")
    stripped = b[0:4] + b[body_start:body_end] + b[i:i + 4]
    p = {"size": size, "weight": (size - wit_len) * 3 + size, "version": version, "locktime": locktime,
         "segwit": segwit, "nin": nin, "nout": nout, "amount": sum(o["value"] for o in vout),
         "rbf": any(x["sequence"] < 0xFFFFFFFE for x in vin), "opret": any(o["type"] == 5 for o in vout),
         "witness_bytes": wit_len, "base_size": len(stripped),
         "txid": hashlib.sha256(hashlib.sha256(stripped).digest()).digest()[::-1].hex()}
    if full:
        p["vin"], p["vout"] = vin, vout
        p["wtxid"] = hashlib.sha256(hashlib.sha256(b).digest()).digest()[::-1].hex()
    return p


# ================================================================ anatomy (lab)
def der_signature(d):
    """ECDSA signature in DER + 1 sighash byte, or None."""
    if len(d) < 9 or len(d) > 73 or d[0] != 0x30 or d[1] != len(d) - 3 or d[2] != 0x02:
        return None
    rl = d[3]
    if 5 + rl >= len(d) or d[4 + rl] != 0x02:
        return None
    sl = d[5 + rl]
    if 6 + rl + sl != len(d) - 1:
        return None
    s_ = int.from_bytes(d[6 + rl:6 + rl + sl], "big")
    return {"kind": "ECDSA", "sighash": d[-1], "sighash_name": SIGHASH.get(d[-1], f"0x{d[-1]:02x}"),
            "r_bytes": rl, "s_bytes": sl, "low_s": s_ <= SECP_N // 2, "bytes": len(d)}


def pubkey_kind(d):
    if len(d) == 33 and d[0] in (2, 3):
        return "compressed"
    if len(d) == 65 and d[0] == 4:
        return "uncompressed"
    return None


def script_features(sc):
    ops = list(iter_ops(sc))
    codes = [o for o, _ in ops]
    f = {}
    if codes and codes[-1] in (0xAE, 0xAF) and len(codes) >= 3 and 0x51 <= codes[0] <= 0x60 and 0x51 <= codes[-2] <= 0x60:
        f["multisig"] = f"{codes[0] - 0x50}-of-{codes[-2] - 0x50}"
    if 0xBA in codes:
        f["checksigadd"] = True
    if 0xB1 in codes:
        f["cltv"] = True
    if 0xB2 in codes:
        f["csv"] = True
    if any(c in (0xA8, 0xA9, 0xA6, 0xAA) for c in codes) and any(c in (0x87, 0x88) for c in codes):
        f["hashlock"] = True
    for k in range(len(ops) - 2):
        if ops[k] == (0, b"") and ops[k + 1][0] == 0x63 and ops[k + 2][1] == b"ord":
            ctype, body, j = None, b"", k + 3
            while j < len(ops) and ops[j][0] != 0x68:
                op, d = ops[j]
                if op == 0:
                    j += 1
                    while j < len(ops) and ops[j][0] != 0x68:
                        body += ops[j][1] or b""
                        j += 1
                    break
                if (d == b"\x01" or op == 0x51) and j + 1 < len(ops):
                    ctype = (ops[j + 1][1] or b"").decode("utf-8", "replace")
                j += 2
            f["inscription"] = {"content_type": ctype, "body_bytes": len(body),
                                "text": (printable(body) or "")[:600] if ctype and ctype.startswith("text/") else None}
            break
    return f


def opreturn_protocol(spk):
    """Known OP_RETURN conventions: protocols agree on a prefix, nothing enforces it."""
    rest = spk[1:]
    if rest[:1] == b"\x5d":
        return "runes"
    data = b"".join(d or b"" for _, d in iter_ops(rest))
    for pre, name in ((b"omni", "omni"), (b"X2", "stacks"), (b"id", "blockstack"), (b"=:", "thorchain"),
                      (b"SWAP:", "thorchain"), (b"ord", "ordinals")):
        if data.startswith(pre):
            return name
    return None


def anatomy(hx):
    """Every field of the raw transaction with its byte range (language-neutral codes),
    plus what can be read from it: signatures, sighash, keys, scripts, Taproot, data."""
    b = bytes.fromhex(hx)
    seg = []

    def add(a, z, code, grp, **args):
        seg.append([a, z, code, grp, args])

    def varint(i, code, **args):
        n, j = read_varint(b, i)
        add(i, j, code, "len", n=n, **args)
        return n, j

    version = int.from_bytes(b[0:4], "little")
    add(0, 4, "version", "tx", v=version)
    segwit = len(b) > 6 and b[4] == 0 and b[5] != 0
    i = 4
    if segwit:
        add(4, 5, "marker", "tx")
        add(5, 6, "flag", "tx")
        i = 6
    nin, i = varint(i, "n_in")
    vin = []
    for k in range(nin):
        prev = b[i:i + 32][::-1].hex()
        add(i, i + 32, "in_txid", "in", k=k, txid=prev)
        vout_n = int.from_bytes(b[i + 32:i + 36], "little")
        add(i + 32, i + 36, "in_vout", "in", k=k, n=vout_n)
        i += 36
        ln, i = varint(i, "in_ss_len", k=k)
        ss = b[i:i + ln]
        if ln:
            add(i, i + ln, "in_ss", "in", k=k, asm=script_asm(ss, 300))
        i += ln
        seq = int.from_bytes(b[i:i + 4], "little")
        add(i, i + 4, "in_seq", "in", k=k, hex=f"0x{seq:08x}", notes=sequence_notes(seq, version))
        i += 4
        vin.append({"n": k, "txid": prev, "vout": vout_n, "script_sig": ss, "sequence": seq, "witness": []})
    nout, i = varint(i, "n_out")
    vout = []
    for k in range(nout):
        v = int.from_bytes(b[i:i + 8], "little")
        add(i, i + 8, "out_value", "out", k=k, sat=v)
        i += 8
        ln, i = varint(i, "out_spk_len", k=k)
        spk = b[i:i + ln]
        add(i, i + ln, "out_spk", "out", k=k, type=out_code(spk), addr=address_of(spk))
        i += ln
        vout.append({"n": k, "value": v, "spk": spk, "type": out_code(spk), "address": address_of(spk)})
    if segwit:
        for inp in vin:
            k = inp["n"]
            cnt, i = varint(i, "wit_count", k=k)
            for j in range(cnt):
                ln, i = varint(i, "wit_len", k=k, j=j)
                inp["witness"].append((i, b[i:i + ln]))
                i += ln
    locktime = int.from_bytes(b[i:i + 4], "little")
    add(i, i + 4, "locktime", "tx", v=locktime, kind=locktime_kind(locktime))
    p = parse_tx(hx, full=True)

    sigs, pubkeys, features, inputs = [], {}, {}, []
    for inp in vin:
        k, ss, wit = inp["n"], inp["script_sig"], inp["witness"]
        info = {"n": k, "txid": inp["txid"], "vout": inp["vout"], "sequence": f"0x{inp['sequence']:08x}",
                "notes": sequence_notes(inp["sequence"], version), "items": [],
                "script_sig_bytes": len(ss), "witness_items": len(wit), "form": None, "script": None}
        pushes = [d for op, d in iter_ops(ss) if d is not None] if ss else []
        info["sigops"] = script_sigops(ss, False) * 4
        for d in pushes:
            sg = der_signature(d)
            if sg:
                sigs.append({**sg, "input": k})
                info["items"].append({"t": "sig_ecdsa", "sighash": sg["sighash_name"]})
            elif pubkey_kind(d):
                pubkeys[pubkey_kind(d)] = pubkeys.get(pubkey_kind(d), 0) + 1
                info["items"].append({"t": "pubkey", "kind": pubkey_kind(d)})
        nested = False
        if pushes and len(pushes[-1]) > 3 and not der_signature(pushes[-1]) and not pubkey_kind(pushes[-1]):
            last = pushes[-1]
            if len(pushes) == 1 and len(last) in (22, 34) and last[0] == 0:
                nested = True
            elif not wit:
                info["form"] = "p2sh"
                info["script"], info["script_kind"] = script_asm(last, 1500), "redeem"
                info["sigops"] += script_sigops(last, True) * 4
                for kf, vf in script_features(last).items():
                    features.setdefault(kf, []).append((k, vf))
        items = [d for _, d in wit]
        annex = len(items) >= 2 and items[-1][:1] == b"\x50"
        core = items[:-1] if annex else items
        ctrl = core[-1] if core else b""
        taproot_sp = len(core) >= 2 and len(ctrl) >= 33 and (len(ctrl) - 33) % 32 == 0 and ctrl[0] & 0xFE == 0xC0
        for j, (pos, d) in enumerate(wit):
            sg = der_signature(d)
            if annex and j == len(items) - 1:
                item = {"t": "annex"}
                features.setdefault("annex", []).append((k, len(d)))
            elif sg:
                sigs.append({**sg, "input": k})
                item = {"t": "sig_ecdsa", "sighash": sg["sighash_name"]}
            elif (len(core) == 1 or (taproot_sp and j < len(core) - 2)) and len(d) in (64, 65) and j < len(core):
                sh = d[64] if len(d) == 65 else 0
                sigs.append({"kind": "Schnorr", "sighash": sh, "sighash_name": SIGHASH.get(sh, f"0x{sh:02x}"), "bytes": len(d), "input": k})
                item = {"t": "sig_schnorr", "sighash": SIGHASH.get(sh, f"0x{sh:02x}")}
            elif taproot_sp and j == len(core) - 1:
                depth = (len(d) - 33) // 32
                item = {"t": "control", "leaf": f"0x{d[0] & 0xFE:02x}", "depth": depth}
                features.setdefault("taproot_depth", []).append((k, depth))
            elif taproot_sp and j == len(core) - 2:
                item = {"t": "tapscript", "asm": script_asm(d, 200)}
                info["script"], info["script_kind"] = script_asm(d, 1500), "tapscript"
                for kf, vf in script_features(d).items():
                    features.setdefault(kf, []).append((k, vf))
            elif pubkey_kind(d):
                item = {"t": "pubkey", "kind": pubkey_kind(d)}
                pubkeys[pubkey_kind(d)] = pubkeys.get(pubkey_kind(d), 0) + 1
            elif not d:
                item = {"t": "empty"}
            elif j == len(core) - 1 and len(core) >= 2 and not taproot_sp:
                item = {"t": "witness_script", "asm": script_asm(d, 200)}
                info["script"], info["script_kind"] = script_asm(d, 1500), "witness_script"
                for kf, vf in script_features(d).items():
                    features.setdefault(kf, []).append((k, vf))
            else:
                item = {"t": "data"}
            add(pos, pos + len(d), "wit_item", "wit", k=k, j=j, bytes=len(d), item=item)
            info["items"].append(item)
        if wit:
            if len(core) == 1 and len(core[0]) in (64, 65):
                info["form"] = "tr_key"
            elif taproot_sp:
                info["form"] = "tr_script"
            elif len(core) == 2 and pubkey_kind(core[1]):
                info["form"] = "p2sh_p2wpkh" if nested else "p2wpkh"
                info["sigops"] += 1
            elif core:
                info["form"] = "p2sh_p2wsh" if nested else "p2wsh"
                info["sigops"] += script_sigops(core[-1], True)
            else:
                info["form"] = "other"
        elif not ss:
            info["form"] = "empty"
        elif info["form"] is None:
            info["form"] = "p2pkh" if len(pushes) == 2 and pubkey_kind(pushes[1]) else "other"
        inputs.append(info)

    outputs = []
    for o in vout:
        x = {"n": o["n"], "value": o["value"], "type": o["type"], "address": o["address"],
             "script_asm": script_asm(o["spk"], 600), "script_bytes": len(o["spk"])}
        if o["type"] == "op_return":
            d = b"".join(dd or b"" for _, dd in iter_ops(o["spk"][1:]))
            x["op_return"] = {"bytes": len(d), "hex": d.hex()[:2000], "text": printable(d), "protocol": opreturn_protocol(o["spk"])}
        if o["type"] == "bare_multisig":
            x["multisig"] = script_features(o["spk"]).get("multisig")
        outputs.append(x)

    out_sigops = sum(script_sigops(o["spk"], False) for o in vout) * 4
    return {"segments": seg, "bytes": len(b), "txid": p["txid"], "wtxid": p["wtxid"], "version": version, "segwit": segwit,
            "locktime": locktime, "locktime_kind": locktime_kind(locktime),
            "size": len(b), "base_size": p["base_size"], "witness_size": len(b) - p["base_size"],
            "weight": p["weight"], "vsize": (p["weight"] + 3) // 4, "n_in": nin, "n_out": nout,
            "total_out": sum(o["value"] for o in vout), "rbf": p["rbf"],
            "sigops": out_sigops + sum(x["sigops"] for x in inputs), "sigops_outputs": out_sigops,
            "signatures": sigs, "pubkeys": pubkeys, "features": features, "inputs": inputs, "outputs": outputs,
            "coinbase": nin == 1 and vin[0]["txid"] == "0" * 64 and vin[0]["vout"] == 0xFFFFFFFF}


# ================================================================ census (whole mempool)
_TAG_ID, _TAG_NAME = {}, []


def _tag(cat, val):
    key = (cat, str(val))
    i = _TAG_ID.get(key)
    if i is None:
        i = _TAG_ID[key] = len(_TAG_NAME)
        _TAG_NAME.append(key)
    return i


def _bucket(v, edges, labels):
    return labels[bisect.bisect_right(edges, v) - 1]


COUNT_B = ([1, 2, 3, 4, 6, 11, 51], ["1", "2", "3", "4-5", "6-10", "11-50", "51+"])
SIZE_B = ([0, 150, 250, 500, 1000, 10000, 100000], ["<150", "150-249", "250-499", "500-999", "1000-9999", "10000-99999", ">=100000"])
VALUE_B = ([0, 1, 546, 1000, 10_000, 100_000, 1_000_000, 10_000_000, 100_000_000, 1_000_000_000],
           ["0", "1-545", "546-999", "1k-10k", "10k-100k", "0.001-0.01", "0.01-0.1", "0.1-1", "1-10", ">=10"])
OPB_B = ([0, 1, 41, 81, 201, 1001], ["0", "1-40", "41-80", "81-200", "201-1000", ">1000"])


def census_tags(hx, height, a=None):
    """Compact summary of one transaction for the census: tuple of (tag id, how many times)."""
    a = a or anatomy(hx)
    c = {}

    def put(cat, val, n=1):
        k = _tag(cat, val)
        c[k] = c.get(k, 0) + n

    put("version", a["version"])
    put("segwit", "yes" if a["segwit"] else "no")
    put("n_input", _bucket(a["n_in"], *COUNT_B))
    put("n_output", _bucket(a["n_out"], *COUNT_B))
    put("size", _bucket(a["vsize"], *SIZE_B))
    lt = a["locktime"]
    put("locktime", a["locktime_kind"])
    if a["locktime_kind"] == "height":
        put("locktime_height", "near_tip" if height and height - 100 <= lt <= height + 1 else "other")
    seqs = [int(i["sequence"], 16) for i in a["inputs"]]
    if lt:
        put("locktime_active", "active" if any(q != 0xFFFFFFFF for q in seqs) else "ignored")
    for q in seqs:
        if a["version"] >= 2 and not q & (1 << 31):
            put("sequence", f"rel_time:{q & 0xFFFF}" if q & (1 << 22) else f"rel_blocks:{q & 0xFFFF}")
        elif q == 0xFFFFFFFF:
            put("sequence", "final")
        elif q == 0xFFFFFFFE:
            put("sequence", "fffffffe")
        elif q == 0xFFFFFFFD:
            put("sequence", "fffffffd")
        else:
            put("sequence", "other_rbf")
    put("rbf", "yes" if a["rbf"] else "no")
    for i in a["inputs"]:
        put("input_form", i["form"])
        put("scriptsig", "present" if i["script_sig_bytes"] else "empty")
        put("witness_items", str(i["witness_items"]) if i["witness_items"] < 5 else "5+")
    for sg in a["signatures"]:
        put("sig_kind", sg["kind"])
        put("sighash", sg["sighash_name"])
        put("sig_len", f"{sg['kind']}:{sg['bytes']}")
        if sg["kind"] == "ECDSA":
            put("low_s", "low" if sg["low_s"] else "high")
    for k, v in a["pubkeys"].items():
        put("pubkey", k, v)
    f = a["features"]
    for _, v in f.get("multisig", []):
        put("script", f"multisig:{v}")
    for key in ("checksigadd", "cltv", "csv", "hashlock"):
        if f.get(key):
            put("script", key, len(f[key]))
    for _, d in f.get("taproot_depth", []):
        put("taproot_depth", str(d))
    if f.get("annex"):
        put("annex", "present", len(f["annex"]))
    for _, v in f.get("inscription", []):
        put("inscription", v["content_type"] or "unknown")
    for o in a["outputs"]:
        put("output_type", o["type"])
        put("output_value", _bucket(o["value"], *VALUE_B))
        if o.get("op_return"):
            put("op_return", o["op_return"]["protocol"] or "unknown")
            put("op_return_bytes", _bucket(o["op_return"]["bytes"], *OPB_B))
    if not any(o.get("op_return") for o in a["outputs"]):
        put("op_return", "none")
    return tuple(c.items())



# ================================================================ charts (per-transaction features)
# Shape classes. Guesses from the shape of the transaction (inputs, outputs, equal amounts, data):
# nothing in Bitcoin says what a transaction "is".
CLASSES = ["payment", "single", "consolidation", "batch", "coinjoin", "data"]
_COMBO = {"in": ([], {}), "out": ([], {}), "sig": ([], {})}


def _combo(kind, counter):
    key = ",".join(f"{k}:{v}" for k, v in sorted(counter.items()))
    names, ids = _COMBO[kind]
    i = ids.get(key)
    if i is None:
        i = ids[key] = len(names)
        names.append(key)
    return i


def classify(a):
    outs, nin, nout = a["outputs"], a["n_in"], a["n_out"]
    if a["features"].get("inscription") or any(o.get("op_return") for o in outs):
        return 5                                   # tokens and data (Ordinals, Runes, OP_RETURN)
    vals = [o["value"] for o in outs if o["value"] > 0]
    equal = max(Counter(vals).values()) if vals else 0
    if nin >= 3 and nout >= 4 and equal >= 3:
        return 4                                   # coinjoin: several inputs, several identical outputs
    if nout >= 5:
        return 3                                   # batch payment
    if nout == 1:
        return 2 if nin >= 3 else 1                # consolidation / single send
    return 0                                       # payment (+ change)


def chart_features(a):
    """(class, input combo, output combo, signature combo, witness bytes, flags) of one transaction."""
    forms = [i["form"] for i in a["inputs"]]
    sig = Counter(f"{forms[s['input']] if s['input'] < len(forms) else 'other'};{s['kind']};{s['sighash_name']};{s['bytes']}"
                  for s in a["signatures"])
    flags = (1 if a["rbf"] else 0) | (2 if any(o.get("op_return") for o in a["outputs"]) else 0) \
        | (4 if a["features"].get("inscription") else 0) | (8 if a["segwit"] else 0) \
        | (16 if any((o.get("op_return") or {}).get("protocol") == "runes" for o in a["outputs"]) else 0)
    return (classify(a), _combo("in", Counter(forms)), _combo("out", Counter(o["type"] for o in a["outputs"])),
            _combo("sig", sig), a["witness_size"], flags)


# ================================================================ RPC
class RPC:
    def __init__(self, url, cookie_path=None, user=None, password=None):
        self.url, self.cookie_path = url, cookie_path
        self.user, self.password = user, password

    def _auth(self):
        if self.user:
            cred = f"{self.user}:{self.password or ''}"
        elif self.cookie_path:
            try:
                with open(self.cookie_path) as f:   # the cookie changes at every node restart
                    cred = f.read().strip()
            except OSError as e:
                raise RuntimeError(f"cannot read the cookie file {self.cookie_path}: {e.strerror}. "
                                   "Is the node running with server=1? Is the path right?")
        else:
            raise RuntimeError("no RPC credentials: set a cookie file or a user and password")
        return "Basic " + base64.b64encode(cred.encode()).decode()

    def _post(self, payload, timeout=300):
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), headers={
            "Content-Type": "application/json", "Authorization": self._auth()})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise RuntimeError("RPC 401: wrong user/password or cookie")
            if e.code == 403:
                raise RuntimeError("RPC 403: the node refuses this address (check rpcallowip)")
            try:
                return json.load(e)
            except Exception:
                raise RuntimeError(f"RPC HTTP {e.code}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"cannot reach the node at {self.url}: {e.reason}")

    def call(self, method, *params):
        resp = self._post({"jsonrpc": "1.0", "id": 0, "method": method, "params": list(params)})
        if resp.get("error"):
            raise RuntimeError(f"RPC {method}: {resp['error'].get('message', resp['error'])}")
        return resp["result"]

    def batch(self, calls):
        if not calls:
            return []
        resp = self._post([{"jsonrpc": "1.0", "id": i, "method": m, "params": list(p)}
                           for i, (m, p) in enumerate(calls)])
        out = [None] * len(calls)
        for item in resp:
            if not item.get("error"):
                out[item["id"]] = item["result"]
        return out


class FakeRPC:
    """Fake mempool for --demo: realistic transactions (real hex, valid-looking signatures),
    CPFP children, RBF, zero and sub-1 sat/vB fees, inscriptions, OP_RETURN, a block every ~90 s."""

    def __init__(self):
        self.url = "demo"
        self.txs = {}
        self.height = 925_000
        self.last = time.time()
        self.next_block = self.last + random.expovariate(1 / 90)
        for _ in range(6000):
            self._add(time.time() - random.expovariate(1 / 1800))

    @staticmethod
    def _varint(n):
        return bytes([n]) if n < 0xFD else b"\xfd" + n.to_bytes(2, "little")

    @staticmethod
    def _der():
        r = os.urandom(32)
        s = (random.randrange(1, SECP_N // 2)).to_bytes(32, "big")
        r = r if r[0] < 0x80 else b"\x00" + r
        sh = random.choices([0x01, 0x83, 0x81, 0x03, 0x02], [96, 2, 1, 0.6, 0.4])[0]
        body = b"\x02" + bytes([len(r)]) + r + b"\x02" + bytes([len(s)]) + s
        return b"\x30" + bytes([len(body)]) + body + bytes([sh])

    def _add(self, t=None, prevout=None, rate=None, parent=None):
        nin = random.choice([1] * 8 + [2, 2, 3, 5]) if random.random() > 0.03 else random.randint(6, 60)
        nout = random.choice([1, 2, 2, 2, 2, 3]) if random.random() > 0.03 else random.randint(5, 80)
        if nin >= 6 and random.random() < 0.6:
            nout = 1                                          # consolidation
        coinjoin = random.random() < 0.012
        if coinjoin:
            nin = nout = random.choice([5, 5, 8, 20, 40])
        legacy_in = random.random() < 0.12
        insc = random.random() < 0.03
        seq = random.choices([b"\xfd\xff\xff\xff", b"\xff\xff\xff\xff", b"\xfe\xff\xff\xff", b"\x90\x00\x00\x00"], [70, 22, 7, 1])[0]
        version = b"\x03\x00\x00\x00" if random.random() < 0.04 else b"\x01\x00\x00\x00" if random.random() < 0.02 else b"\x02\x00\x00\x00"
        p = [version, b"\x00\x01", self._varint(nin)]
        for k in range(nin):
            if k == 0 and parent:
                p.append(bytes.fromhex(parent)[::-1] + (0).to_bytes(4, "little"))
            else:
                p.append(prevout if (k == 0 and prevout) else os.urandom(36))
            if legacy_in:
                sig = self._der()
                ss = bytes([len(sig)]) + sig + b"\x21\x02" + os.urandom(32)
                p += [bytes([len(ss)]) + ss]
            else:
                p.append(b"\x00")
            p.append(seq)
        opret = random.random() < 0.04
        p.append(self._varint(nout + opret))
        amount = random.lognormvariate(-3.5, 2.3)
        cj_value = random.choice([100_000, 1_000_000, 5_000_000, 50_000_000])
        for _ in range(nout):
            v = cj_value if coinjoin else int(amount / nout * random.uniform(0.2, 1.8) * 1e8)
            r = random.random()
            spk = (b"\x76\xa9\x14" + os.urandom(20) + b"\x88\xac" if r < 0.2 else b"\xa9\x14" + os.urandom(20) + b"\x87" if r < 0.3
                   else b"\x51\x20" + os.urandom(32) if r < 0.6 else b"\x00\x14" + os.urandom(20))
            p += [v.to_bytes(8, "little"), bytes([len(spk)]), spk]
        if opret:
            data = random.choice([b"Hello from the demo mempool", os.urandom(40), b"=:ETH.ETH:0xabc:0/1/0"])
            spk = b"\x6a" + bytes([len(data)]) + data if random.random() < 0.7 else b"\x6a\x5d\x04\x14\x01\x14\x00"
            p += [(0).to_bytes(8, "little"), bytes([len(spk)]), spk]
        for k in range(nin):
            if legacy_in:
                p.append(b"\x00")
            elif insc and k == 0:
                body = b"Demo inscription: " + b"lorem ipsum " * random.randint(2, 18)
                env = b"\x00\x63\x03ord\x01\x01\x0atext/plain\x00" + bytes([0x4c, len(body)]) + body + b"\x68"
                script = b"\x20" + os.urandom(32) + b"\xac" + env
                p += [b"\x03", b"\x40", os.urandom(64), self._varint(len(script)), script, b"\x21", b"\xc0" + os.urandom(32)]
            elif random.random() < 0.55:
                p += [b"\x01", b"\x40", os.urandom(64)]
            else:
                sig = self._der()
                p += [b"\x02", bytes([len(sig)]), sig, b"\x21", b"\x02" + os.urandom(32)]
        p.append(b"\x00\x00\x00\x00")
        h = b"".join(p).hex()
        parsed = parse_tx(h)
        vsize = (parsed["weight"] + 3) // 4
        if rate is None:
            rate = random.lognormvariate(3.2, 0.6) if parent else 0.0 if random.random() < 0.03 else random.lognormvariate(1.1, 1.25)
        txid = parsed["txid"]
        self.txs[txid] = {"hex": h, "fee": int(rate * vsize), "weight": parsed["weight"], "vsize": vsize,
                          "time": int(t or time.time()), "parents": [parent] if parent else []}
        return txid

    def _tick(self):
        now = time.time()
        dt, self.last = now - self.last, now
        for _ in range(max(0, int(random.gauss(5 * dt, math.sqrt(5 * dt + 1))))):
            if self.txs and random.random() < 0.07:
                self._add(parent=random.choice(list(self.txs)))
            else:
                self._add()
        if self.txs and random.random() < 0.2 * dt:
            old = random.choice(list(self.txs))
            o = self.txs.pop(old)
            self._add(prevout=bytes.fromhex(o["hex"])[7:43], rate=o["fee"] / o["vsize"] * 1.6 + 1)
        if now >= self.next_block:
            self.next_block = now + random.expovariate(1 / 90)
            self.height += 1
            order = sorted(self.txs, key=lambda t: -self.txs[t]["fee"] / self.txs[t]["vsize"])
            w = 0
            for t in order:
                if t in self.txs and not any(p in self.txs for p in self.txs[t]["parents"]) and w + self.txs[t]["weight"] <= 3_992_000:
                    w += self.txs[t]["weight"]
                    del self.txs[t]

    def _entry(self, t):
        x = self.txs[t]
        parents = [p for p in x["parents"] if p in self.txs]
        children = [c for c, y in self.txs.items() if t in y["parents"]]
        anc = [x] + [self.txs[p] for p in parents]
        desc = [x] + [self.txs[c] for c in children]
        return {"vsize": x["vsize"], "weight": x["weight"], "time": x["time"], "height": self.height,
                "fees": {"base": x["fee"] / 1e8, "modified": x["fee"] / 1e8,
                         "ancestor": sum(a["fee"] for a in anc) / 1e8, "descendant": sum(d["fee"] for d in desc) / 1e8},
                "ancestorcount": len(anc), "ancestorsize": sum(a["vsize"] for a in anc),
                "descendantcount": len(desc), "descendantsize": sum(d["vsize"] for d in desc),
                "depends": parents, "spentby": children, "bip125-replaceable": True, "unbroadcast": False}

    def call(self, method, *params):
        if method == "getrawmempool":
            self._tick()
            return list(self.txs)
        if method == "getmempoolinfo":
            vb = sum(x["vsize"] for x in self.txs.values())
            return {"size": len(self.txs), "bytes": vb, "usage": int(vb * 2.6), "maxmempool": 300_000_000,
                    "mempoolminfee": 0.000001, "total_fee": sum(x["fee"] for x in self.txs.values()) / 1e8}
        if method == "getmempoolentry":
            if params[0] not in self.txs:
                raise RuntimeError("Transaction not in mempool")
            return self._entry(params[0])
        if method == "getrawtransaction":
            if params[0] not in self.txs:
                raise RuntimeError("No such mempool transaction")
            return self.txs[params[0]]["hex"]
        if method == "gettxout":
            if params[0] in self.txs:
                return None
            rnd = random.Random(params[0] + str(params[1]))
            spk = b"\x00\x14" + bytes(rnd.getrandbits(8) for _ in range(20)) if rnd.random() < 0.6 else b"\x51\x20" + bytes(rnd.getrandbits(8) for _ in range(32))
            return {"value": round(rnd.lognormvariate(-3, 2), 8), "confirmations": rnd.randint(1, 50000),
                    "scriptPubKey": {"hex": spk.hex()}}
        if method == "getblockchaininfo":
            return {"chain": "main", "blocks": self.height}
        if method == "getnetworkinfo":
            return {"version": 320100, "subversion": "/Satoshi:32.1.0/ (demo)"}
        raise RuntimeError(f"demo: {method} not implemented")

    def batch(self, calls):
        out = []
        for m, p in calls:
            try:
                out.append(self.call(m, *p))
            except Exception:
                out.append(None)
        return out


# ================================================================ mempool state
class Tx:
    __slots__ = ("fee", "weight", "vsize", "size", "amount", "nin", "nout", "time", "parents", "rbf", "ver", "opret")

    @property
    def rate(self):
        return self.fee / self.vsize if self.vsize else 0.0


class Mempool(threading.Thread):
    def __init__(self, rpc, interval=2.0):
        super().__init__(daemon=True)
        self.rpc, self.interval = rpc, interval
        self.lock = threading.RLock()
        self.pool, self.tags, self.feat = {}, {}, {}
        self.rar, self.rar_counts, self.rar_n, self.rar_sorted = {}, {}, 0, []
        self.info, self.error, self.chain, self.node = None, None, None, None
        self.max_new = 10000

    def set_rpc(self, rpc):
        with self.lock:
            self.rpc = rpc
            self.pool, self.tags, self.rar, self.feat = {}, {}, {}, {}
            self.info, self.error, self.chain = None, None, None

    def run(self):
        last_rar = 0
        while True:
            t0 = time.time()
            try:
                if self.chain is None:
                    self.connect()
                self.poll()
                if t0 - last_rar > 15:
                    self.compute_rarity()
                    last_rar = time.time()
                self.error = None
            except Exception as e:
                self.error = str(e)
                self.chain = None
                time.sleep(3)
            time.sleep(max(0.2, self.interval - (time.time() - t0)))

    def connect(self):
        chain = self.rpc.call("getblockchaininfo")["chain"]
        if chain == "main":
            NET.update({"hrp": "bc", "p2pkh": 0, "p2sh": 5})
        else:
            NET.update({"hrp": "bcrt" if chain == "regtest" else "tb", "p2pkh": 111, "p2sh": 196})
        try:
            self.node = self.rpc.call("getnetworkinfo").get("subversion")
        except Exception:
            self.node = None
        self.chain = chain

    def poll(self):
        ids = self.rpc.call("getrawmempool", False)
        idset = set(ids)
        with self.lock:
            for t in self.pool.keys() - idset:
                del self.pool[t]
                self.tags.pop(t, None)
                self.feat.pop(t, None)
        new = [t for t in ids if t not in self.pool][: self.max_new]
        for i in range(0, len(new), 400):
            chunk = new[i:i + 400]
            calls = []
            for t in chunk:
                calls += [("getmempoolentry", (t,)), ("getrawtransaction", (t, False))]
            res = self.rpc.batch(calls)
            with self.lock:
                for k, t in enumerate(chunk):
                    e, hx = res[2 * k], res[2 * k + 1]
                    if not e or not hx:
                        continue
                    p = parse_tx(hx)
                    x = Tx()
                    x.size, x.weight, x.amount = p["size"], p["weight"], p["amount"] / 1e8
                    x.nin, x.nout, x.rbf, x.ver, x.opret = p["nin"], p["nout"], p["rbf"], p["version"], p["opret"]
                    x.vsize = e["vsize"]
                    x.fee = round((e["fees"]["base"] if "fees" in e else e["fee"]) * 1e8)
                    x.time = e.get("time", int(time.time()))
                    x.parents = tuple(e.get("depends", ()))
                    self.pool[t] = x
                    try:
                        a = anatomy(hx)
                        self.tags[t] = census_tags(hx, e.get("height"), a)
                        self.feat[t] = chart_features(a)
                    except Exception as err:   # an unusual tx must never stop the explorer
                        print("census:", t, err)
        self.info = self.rpc.call("getmempoolinfo")

    # ---------------------------------------------------------------- rarity
    def compute_rarity(self):
        """Rarity = sum over the tx's traits of -log2(share of mempool txs that have that trait)."""
        with self.lock:
            items = list(self.tags.items())
        n = len(items)
        if not n:
            return
        cnt = {}
        for _, tg in items:
            for k, _ in tg:
                cnt[k] = cnt.get(k, 0) + 1
        bits = {k: -math.log2(c / n) for k, c in cnt.items()}
        scores = {t: sum(bits[k] for k, _ in tg) for t, tg in items}
        srt = sorted(scores.values())
        self.rar = {t: (sc, bisect.bisect_left(srt, sc) / n * 100) for t, sc in scores.items()}
        self.rar_counts, self.rar_n, self.rar_sorted = cnt, n, srt

    def rarity(self, txid):
        tg = self.tags.get(txid)
        if tg is None or not self.rar_n:
            return {"found": False}
        n, cnt = self.rar_n, self.rar_counts
        traits = []
        for k, items in tg:
            c = max(1, cnt.get(k, 1))
            cat, val = _TAG_NAME[k]
            traits.append({"cat": cat, "val": val, "tx": c, "share": c / n * 100, "bits": -math.log2(min(1, c / n)), "count": items})
        traits.sort(key=lambda r: r["share"])
        score = sum(r["bits"] for r in traits)
        return {"found": True, "score": score, "percentile": bisect.bisect_left(self.rar_sorted, score) / n * 100,
                "of": n, "rank": n - bisect.bisect_left(self.rar_sorted, score), "traits": traits}

    # ---------------------------------------------------------------- census
    def census(self):
        with self.lock:
            items = list(self.tags.items())
        agg = {}
        for _, tg in items:
            for k, cnt in tg:
                a = agg.get(k)
                if a is None:
                    a = agg[k] = [0, 0]
                a[0] += 1
                a[1] += cnt
        out = {}
        for k, (tx, it) in agg.items():
            cat, val = _TAG_NAME[k]
            out.setdefault(cat, []).append({"val": val, "tx": tx, "count": it})
        for v in out.values():
            v.sort(key=lambda r: -r["tx"])
        return {"analysed": len(items), "in_mempool": len(self.pool), "categories": out}

    def with_tag(self, cat, val):
        k = _TAG_ID.get((cat, str(val)))
        if k is None:
            return {}
        with self.lock:
            items = list(self.tags.items())
        out = {}
        for t, tg in items:
            for kk, c in tg:
                if kk == k:
                    out[t] = c
                    break
        return out

    # ---------------------------------------------------------------- charts
    def charts(self):
        """Every analysed transaction as columns of numbers (compact enough for 100k+ txs)."""
        with self.lock:
            items = [(t, x, self.feat[t]) for t, x in self.pool.items() if t in self.feat]
        rar = self.rar
        names = ["nin", "nout", "vsize", "weight", "size", "wit", "amt", "fee", "time", "cls", "ic", "oc", "sc", "flags", "rar"]
        cols = {k: [] for k in names}
        for t, x, f in items:
            for k, v in zip(names, (x.nin, x.nout, x.vsize, x.weight, x.size, f[4], round(x.amount * 1e8), x.fee, x.time,
                                    f[0], f[1], f[2], f[3], f[5], round(rar[t][1] * 10) if t in rar else -1)):
                cols[k].append(v)
        return [t for t, _, _ in items], {"n": len(items), "in_mempool": len(self.pool), "classes": CLASSES, "cols": cols,
                                           "combos": {k: list(v[0]) for k, v in _COMBO.items()}}

    # ---------------------------------------------------------------- list + detail
    def rows(self):
        with self.lock:
            items = list(self.pool.items())
        rar = self.rar
        return [(t, round(x.rate, 3), x.fee, x.vsize, x.weight, x.size, x.amount, x.nin, x.nout,
                 x.time, int(x.rbf), int(x.opret), x.ver, round(rar[t][1], 1) if t in rar else None) for t, x in items]

    def detail(self, txid):
        """Everything about one transaction, read live from the node."""
        entry, hx = self.rpc.batch([("getmempoolentry", (txid,)), ("getrawtransaction", (txid, False))])
        if not entry or not hx:
            return {"found": False, "txid": txid}
        p = parse_tx(hx, full=True)
        parents, need = {}, []
        for k, inp in enumerate(p["vin"]):
            if inp["txid"] in self.pool or inp["txid"] in entry.get("depends", []):
                parents.setdefault(inp["txid"], None)
            else:
                need.append(k)
        if parents:
            for t, r in zip(list(parents), self.rpc.batch([("getrawtransaction", (t, False)) for t in parents])):
                parents[t] = parse_tx(r, full=True) if r else None
        prevs = {}
        for k, o in zip(need, self.rpc.batch([("gettxout", (p["vin"][k]["txid"], p["vin"][k]["vout"], False)) for k in need])):
            if o:
                prevs[k] = {"value": round(o["value"] * 1e8), "spk": bytes.fromhex(o["scriptPubKey"]["hex"]), "conf": o.get("confirmations")}
        for k, inp in enumerate(p["vin"]):
            par = parents.get(inp["txid"])
            if par and inp["vout"] < len(par["vout"]):
                o = par["vout"][inp["vout"]]
                prevs[k] = {"value": o["value"], "spk": o["spk"], "conf": 0}
        fee = round((entry["fees"]["base"] if "fees" in entry else entry["fee"]) * 1e8)
        children = entry.get("spentby", [])
        spent_by = {}
        for c in children[:50]:
            r = self.rpc.call("getrawtransaction", c, False)
            for ci in parse_tx(r, full=True)["vin"]:
                if ci["txid"] == txid:
                    spent_by[ci["vout"]] = c

        def hexs(b, n=20000):
            h = b.hex()
            return h if len(h) <= n else h[:n] + "…"

        vin = []
        for k, inp in enumerate(p["vin"]):
            pv = prevs.get(k)
            vin.append({"txid": inp["txid"], "vout": inp["vout"], "value": pv["value"] if pv else None,
                        "address": address_of(pv["spk"]) if pv else None, "prev_type": out_code(pv["spk"]) if pv else None,
                        "prev_conf": pv["conf"] if pv else None, "unconfirmed_parent": inp["txid"] in parents,
                        "sequence": f"0x{inp['sequence']:08x}", "notes": sequence_notes(inp["sequence"], p["version"]),
                        "script_sig": hexs(inp["script_sig"]), "script_sig_asm": script_asm(inp["script_sig"]) if inp["script_sig"] else "",
                        "witness": [{"bytes": len(w), "hex": hexs(w, 600)} for w in inp["witness"]]})
        vout = []
        for o in p["vout"]:
            data = None
            if o["type"] == 5:
                d = b"".join(dd or b"" for _, dd in iter_ops(o["spk"][1:]))
                data = {"hex": d.hex(), "text": printable(d), "bytes": len(d)}
            vout.append({"n": o["n"], "value": o["value"], "type": out_code(o["spk"]), "address": address_of(o["spk"]),
                         "script_asm": script_asm(o["spk"]), "data": data, "spent_by": spent_by.get(o["n"])})
        f = entry.get("fees", {})
        return {"found": True, "txid": txid, "wtxid": p["wtxid"], "hex": hx if len(hx) < 400_000 else hx[:400_000] + "…",
                "hex_len": len(hx) // 2, "version": p["version"], "locktime": p["locktime"], "locktime_kind": locktime_kind(p["locktime"]),
                "segwit": p["segwit"], "size": p["size"], "weight": p["weight"], "vsize": entry["vsize"],
                "witness_bytes": p["witness_bytes"], "fee": fee, "fee_rate": fee / entry["vsize"],
                "modified_fee": round(f.get("modified", fee / 1e8) * 1e8), "time": entry.get("time"), "height": entry.get("height"),
                "rbf": p["rbf"], "bip125": entry.get("bip125-replaceable"), "unbroadcast": entry.get("unbroadcast"),
                "ancestors": {"count": entry.get("ancestorcount"), "vsize": entry.get("ancestorsize"), "fee": round(f.get("ancestor", 0) * 1e8)},
                "descendants": {"count": entry.get("descendantcount"), "vsize": entry.get("descendantsize"), "fee": round(f.get("descendant", 0) * 1e8)},
                "parents": entry.get("depends", []), "children": children,
                "vin_total": sum(v["value"] for v in prevs.values()) if len(prevs) == len(p["vin"]) else None,
                "vout_total": p["amount"], "vin": vin, "vout": vout}


# ================================================================ list queries
COLS = ["txid", "feerate", "fee_sat", "vsize", "weight", "size", "amount_btc", "inputs", "outputs",
        "time", "rbf", "op_return", "version", "rarity"]
FILTERS = {"fee": 1, "feesat": 2, "vb": 3, "wu": 4, "byte": 5, "btc": 6, "in": 7, "out": 8, "rar": 13}


def query(rows, q):
    def num(k):
        v = q.get(k, [""])[0].replace(",", ".")
        try:
            return float(v) if v not in ("", None) else None
        except ValueError:
            return None
    conds = [(c, num(n + "_min"), num(n + "_max")) for n, c in FILTERS.items()]
    conds = [c for c in conds if c[1] is not None or c[2] is not None]
    rbf, opr, ver = q.get("rbf", [""])[0], q.get("opret", [""])[0], q.get("ver", [""])[0]
    now = time.time()
    lo, hi = num("att_min"), num("att_max")        # waiting time, minutes
    if lo is not None:
        conds.append((9, None, now - lo * 60))
    if hi is not None:
        conds.append((9, now - hi * 60, None))
    search = q.get("q", [""])[0].strip().lower()
    out = []
    for r in rows:
        if any(r[c] is None or (a is not None and r[c] < a) or (b is not None and r[c] > b) for c, a, b in conds):
            continue
        if (rbf != "" and str(r[10]) != rbf) or (opr != "" and str(r[11]) != opr) or (ver != "" and str(r[12]) != ver) \
                or (search and search not in r[0]):
            continue
        out.append(r)
    sort = q.get("sort", ["feerate"])[0]
    idx = COLS.index(sort) if sort in COLS else 1
    known = [r for r in out if r[idx] is not None]
    known.sort(key=lambda r: r[idx], reverse=q.get("dir", ["desc"])[0] == "desc")
    return known + [r for r in out if r[idx] is None]


# ================================================================ configuration
def default_datadir():
    system = platform.system()
    if system == "Windows":
        return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Bitcoin")
    if system == "Darwin":
        return os.path.expanduser("~/Library/Application Support/Bitcoin")
    return os.path.expanduser("~/.bitcoin")


def find_cookie(datadir, network=None):
    """Return (cookie path, network) for the first .cookie found."""
    nets = [network] if network else ["main", "testnet4", "test", "signet", "regtest"]
    for net in nets:
        path = os.path.join(datadir, COOKIE_SUBDIR[net], ".cookie")
        if os.path.exists(path):
            return path, net
    return os.path.join(datadir, COOKIE_SUBDIR[network or "main"], ".cookie"), network or "main"


CONFIG_KEYS = ["rpc_url", "rpc_user", "rpc_password", "cookie", "datadir", "network"]


def load_settings(args, config_path):
    """Command line > environment > config file > automatic detection."""
    cfg = {}
    if os.path.exists(config_path):
        cp = configparser.ConfigParser()
        cp.read(config_path, encoding="utf-8")
        if cp.has_section("node"):
            cfg = {k: v for k, v in cp.items("node") if k in CONFIG_KEYS and v != ""}
    env = {k: os.environ.get("MEMPOOL_EXPLORER_" + k.upper()) for k in CONFIG_KEYS}
    s = {}
    for k in CONFIG_KEYS:
        s[k] = getattr(args, k, None) or env[k] or cfg.get(k) or None
    s["datadir"] = os.path.expanduser(s["datadir"]) if s["datadir"] else default_datadir()
    net = s["network"]
    if not s["rpc_user"] and not s["cookie"]:
        s["cookie"], net = find_cookie(s["datadir"], net)
    net = net or "main"
    if not s["rpc_url"]:
        s["rpc_url"] = f"http://127.0.0.1:{DEFAULT_PORTS.get(net, 8332)}/"
    s["network"] = net
    return s


def save_settings(config_path, s):
    cp = configparser.ConfigParser()
    cp["node"] = {k: str(s.get(k) or "") for k in CONFIG_KEYS}
    os.makedirs(os.path.dirname(config_path) or ".", exist_ok=True)
    tmp = config_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("# Mempool Explorer settings (written from the web page). Keep this file private:\n"
                "# it may contain your RPC password.\n")
        cp.write(f)
    os.replace(tmp, config_path)
    try:
        os.chmod(config_path, 0o600)
    except OSError:
        pass


def make_rpc(s):
    if s.get("rpc_user"):
        return RPC(s["rpc_url"], user=s["rpc_user"], password=s.get("rpc_password"))
    return RPC(s["rpc_url"], cookie_path=s.get("cookie"))



# ================================================================ desktop integration
APP_NAME = "Mempool Explorer"


def app_dir():
    """Per-user folder for settings and logs, so they survive updates of the program."""
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, APP_NAME)
    if system == "Darwin":
        return os.path.expanduser("~/Library/Application Support/" + APP_NAME)
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "mempool-explorer")


def default_config():
    """explorer.conf next to the script if it exists (portable use), otherwise in the per-user folder."""
    local = os.path.join(HERE, "explorer.conf")
    return local if os.path.exists(local) else os.path.join(app_dir(), "explorer.conf")


def _python(hidden):
    exe = sys.executable
    if platform.system() == "Windows" and hidden:
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w):
            return w
    return exe


def _launch_args(extra, port, config):
    args = [os.path.abspath(__file__)]
    if port != 8080:
        args += ["--port", str(port)]
    if config and os.path.abspath(config) != os.path.abspath(default_config()):
        args += ["--config", os.path.abspath(config)]
    return args + extra


def _write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\r\n" if path.endswith(".vbs") else "\n") as f:
        f.write(text)
    os.chmod(path, mode)


def _shortcut_paths():
    system = platform.system()
    if system == "Windows":
        progs = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
        return {"menu": [os.path.join(progs, APP_NAME + ".vbs"),
                         os.path.join(os.path.expanduser("~"), "Desktop", APP_NAME + ".vbs")],
                "autostart": os.path.join(progs, "Startup", APP_NAME + ".vbs")}
    if system == "Darwin":
        return {"menu": [os.path.expanduser("~/Applications/" + APP_NAME + ".app")],
                "autostart": os.path.expanduser("~/Library/LaunchAgents/org.mempool-explorer.plist")}
    share = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    conf = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return {"menu": [os.path.join(share, "applications", "mempool-explorer.desktop")],
            "autostart": os.path.join(conf, "autostart", "mempool-explorer.desktop")}


def install_status():
    p = _shortcut_paths()
    return {"os": platform.system(), "menu": any(os.path.exists(x) for x in p["menu"]), "autostart": os.path.exists(p["autostart"]),
            "menu_path": p["menu"][0], "autostart_path": p["autostart"]}


def _remove(path):
    if os.path.isdir(path):
        import shutil
        shutil.rmtree(path, ignore_errors=True)
    elif os.path.exists(path):
        os.remove(path)


def install(menu=True, autostart=False, port=8080, config=None):
    """Create (or remove) the app-menu icon and the start-at-login entry. Clicking the icon starts the
    explorer in the background if needed and opens the browser; at login it starts without a browser."""
    system, p = platform.system(), _shortcut_paths()
    open_cmd = [_python(True)] + _launch_args([], port, config)
    login_cmd = [_python(True)] + _launch_args(["--no-browser"], port, config)

    if system == "Windows":
        def vbs(cmd):
            line = " ".join('""' + c + '""' for c in cmd)
            return f'CreateObject("WScript.Shell").Run "{line}", 0, False\n'
        for k, path in enumerate(p["menu"]):
            if not menu:
                _remove(path)
            elif k == 0 or os.path.isdir(os.path.dirname(path)):   # desktop copy only if that folder exists
                _write(path, vbs(open_cmd))
        _write(p["autostart"], vbs(login_cmd)) if autostart else _remove(p["autostart"])
    elif system == "Darwin":
        appdir = p["menu"][0]
        if menu:
            _remove(appdir)
            sh = "#!/bin/sh\nexec " + " ".join("'" + c.replace("'", "'\\''") + "'" for c in open_cmd) + "\n"
            _write(os.path.join(appdir, "Contents", "MacOS", "mempool-explorer"), sh, 0o755)
            _write(os.path.join(appdir, "Contents", "Info.plist"),
                   '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                   '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>\n'
                   f'<key>CFBundleName</key><string>{APP_NAME}</string>\n'
                   '<key>CFBundleIdentifier</key><string>org.mempool-explorer</string>\n'
                   '<key>CFBundleExecutable</key><string>mempool-explorer</string>\n'
                   '<key>CFBundlePackageType</key><string>APPL</string>\n'
                   '<key>LSUIElement</key><true/>\n</dict></plist>\n')
        else:
            _remove(appdir)
        agent = p["autostart"]
        if autostart:
            args = "".join(f"<string>{xml_escape(c)}</string>" for c in login_cmd)
            _write(agent, '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                          '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>\n'
                          '<key>Label</key><string>org.mempool-explorer</string>\n'
                          f'<key>ProgramArguments</key><array>{args}</array>\n'
                          '<key>RunAtLoad</key><true/>\n</dict></plist>\n')
        else:
            _remove(agent)
    else:
        def desktop(cmd, comment):
            ex = " ".join('"' + c.replace('"', '\\"') + '"' for c in cmd)
            return ("[Desktop Entry]\nType=Application\nName=" + APP_NAME + "\nComment=" + comment +
                    "\nExec=" + ex + "\nIcon=utilities-system-monitor\nTerminal=false\nCategories=Network;Finance;\n")
        path = p["menu"][0]
        _write(path, desktop(open_cmd, "Explore the mempool of your Bitcoin node"), 0o755) if menu else _remove(path)
        if autostart:
            _write(p["autostart"], desktop(login_cmd, "Start the Mempool Explorer server") + "X-GNOME-Autostart-enabled=true\n", 0o755)
        else:
            _remove(p["autostart"])
    return install_status()


def already_running(port):
    """True if a Mempool Explorer is already answering on this port."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as r:
            return "version" in json.load(r)
    except Exception:
        return False


# ================================================================ HTTP
STATIC = {"/": "index.html", "/index.html": "index.html", "/lab": "lab.html", "/lab.html": "lab.html", "/i18n.js": "i18n.js", "/common.js": "common.js", "/lab-text.js": "lab-text.js", "/charts": "charts.html", "/charts.html": "charts.html"}
TYPES = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8"}


def make_handler(mp, app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype, extra=None):
            data = body.encode() if isinstance(body, str) else body
            extra = dict(extra or {})
            if len(data) > 20000 and "gzip" in (self.headers.get("Accept-Encoding") or ""):
                data = gzip.compress(data, 5)
                extra["Content-Encoding"] = "gzip"
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in extra.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def js(self, obj, code=200):
            self.send(code, json.dumps(obj, separators=(",", ":")), "application/json")

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path in STATIC:
                    name = STATIC[u.path]
                    with open(os.path.join(WEB, name), encoding="utf-8") as f:
                        body = f.read().replace("__TOKEN__", app["token"])
                    return self.send(200, body, TYPES[os.path.splitext(name)[1]])
                if u.path == "/api/status":
                    s = app["settings"]
                    return self.js({"connected": mp.chain is not None, "error": mp.error, "chain": mp.chain, "node": mp.node,
                                    "demo": app["demo"], "version": __version__, "rpc_url": s.get("rpc_url"),
                                    "analysed": len(mp.tags), "in_mempool": len(mp.pool)})
                if u.path == "/api/settings":
                    s = dict(app["settings"])
                    s["rpc_password"] = "••••••" if s.get("rpc_password") else ""
                    s["auth"] = "password" if s.get("rpc_user") else "cookie"
                    s["config_file"] = app["config_path"]
                    return self.js(s)
                if u.path == "/api/install":
                    return self.js(install_status())
                if u.path == "/api/charts":
                    txids, data = mp.charts()
                    snaps = app.setdefault("snaps", {})
                    sid = secrets.token_hex(4)
                    snaps[sid] = txids
                    for old in list(snaps)[:-3]:      # keep the last three lists, for clicks on points
                        del snaps[old]
                    data["snap"] = sid
                    return self.js(data)
                if u.path == "/api/charts/tx":
                    lst = app.get("snaps", {}).get(q.get("snap", [""])[0]) or []
                    i = int(q.get("i", ["-1"])[0])
                    return self.js({"txid": lst[i] if 0 <= i < len(lst) else None})
                if u.path == "/api/txs":
                    rows = query(mp.rows(), q)
                    limit = min(int(q.get("limit", ["100"])[0]), 5000)
                    offset = int(q.get("offset", ["0"])[0])
                    return self.js({"total": len(rows), "all": len(mp.pool), "info": mp.info, "error": mp.error,
                                    "rows": rows[offset:offset + limit]})
                if u.path == "/api/txs.csv":
                    rows = query(mp.rows(), q)
                    text = "\n".join([",".join(COLS)] + [",".join("" if v is None else str(v) for v in r) for r in rows])
                    return self.send(200, text, "text/csv", {"Content-Disposition": "attachment; filename=mempool.csv"})
                if u.path == "/api/tx":
                    txid = q.get("id", [""])[0].strip().lower()
                    if len(txid) != 64 or any(c not in "0123456789abcdef" for c in txid):
                        return self.js({"found": False, "txid": txid, "invalid": True})
                    return self.js(mp.detail(txid))
                if u.path == "/api/census":
                    return self.js(mp.census())
                if u.path == "/api/census/txs":
                    sel = mp.with_tag(q.get("cat", [""])[0], q.get("val", [""])[0])
                    rows = [r + (sel[r[0]],) for r in query(mp.rows(), q) if r[0] in sel]
                    limit = min(int(q.get("limit", ["50"])[0]), 1000)
                    offset = int(q.get("offset", ["0"])[0])
                    return self.js({"total": len(rows), "rows": rows[offset:offset + limit]})
                if u.path == "/api/rarity":
                    return self.js(mp.rarity(q.get("id", [""])[0].strip().lower()))
                if u.path == "/api/random":
                    with mp.lock:
                        keys = list(mp.pool)
                    return self.js({"txid": random.choice(keys) if keys else None})
                if u.path == "/api/anatomy":
                    txid = q.get("id", [""])[0].strip().lower()
                    node = mp.detail(txid)
                    if not node.get("found"):
                        return self.js({"found": False, "txid": txid})
                    hx = mp.rpc.call("getrawtransaction", txid, False)
                    node.pop("hex", None)
                    return self.js({"found": True, "anatomy": anatomy(hx), "node": node, "hex": hx, "requested": txid})
                self.send(404, "not found", "text/plain")
            except Exception as e:
                self.js({"error": str(e)}, 500)

        def do_POST(self):
            u = urlparse(self.path)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if n > 9_000_000:
                    return self.send(413, "too large", "text/plain")
                body = json.loads(self.rfile.read(n) or b"{}")
                if u.path == "/api/anatomy":   # decode a pasted hex: read-only, nothing is sent to the node
                    hx = str(body.get("hex", "")).strip().lower()
                    if not hx or len(hx) % 2 or any(c not in "0123456789abcdef" for c in hx):
                        return self.js({"found": False, "invalid": True})
                    return self.js({"found": True, "anatomy": anatomy(hx), "node": None})
                if u.path in ("/api/settings", "/api/settings/test", "/api/install"):
                    # Changing the connection needs the token that this server put in its own page:
                    # other websites open in the browser can't read it, and can't send the custom header
                    # without a CORS preflight, which this server never approves.
                    origin = self.headers.get("Origin")
                    if self.headers.get("X-Token") != app["token"] or (origin and urlparse(origin).netloc != self.headers.get("Host")):
                        return self.js({"ok": False, "error": "forbidden"}, 403)
                    if u.path == "/api/install":
                        st = install(menu=bool(body.get("menu")), autostart=bool(body.get("autostart")),
                                     port=app["port"], config=app["config_path"])
                        return self.js({"ok": True, **st})
                    if app["demo"]:
                        return self.js({"ok": False, "error": "demo mode: restart without --demo to connect a node"})
                    s = dict(app["settings"])
                    for k in CONFIG_KEYS:
                        if k in body:
                            v = str(body[k] or "").strip()
                            if k == "rpc_password" and v == "••••••":
                                continue
                            s[k] = v or None
                    if body.get("auth") == "cookie":
                        s["rpc_user"] = s["rpc_password"] = None
                        if not s.get("cookie"):
                            s["cookie"], s["network"] = find_cookie(os.path.expanduser(s.get("datadir") or default_datadir()), s.get("network"))
                    if not s.get("rpc_url"):
                        s["rpc_url"] = f"http://127.0.0.1:{DEFAULT_PORTS.get(s.get('network') or 'main', 8332)}/"
                    rpc = make_rpc(s)
                    try:
                        info = rpc.call("getblockchaininfo")
                    except Exception as e:
                        return self.js({"ok": False, "error": str(e)})
                    if u.path.endswith("/test"):
                        return self.js({"ok": True, "chain": info.get("chain"), "blocks": info.get("blocks")})
                    app["settings"] = s
                    save_settings(app["config_path"], s)
                    mp.set_rpc(rpc)
                    return self.js({"ok": True, "chain": info.get("chain"), "blocks": info.get("blocks")})
                self.send(404, "not found", "text/plain")
            except Exception as e:
                self.js({"ok": False, "error": str(e)}, 200)

    return Handler


def main():
    ap = argparse.ArgumentParser(
        description="Mempool Explorer: a local, read-only explorer for the mempool of your Bitcoin node.",
        epilog="Settings can also come from environment variables (MEMPOOL_EXPLORER_RPC_URL, _RPC_USER, "
               "_RPC_PASSWORD, _COOKIE, _DATADIR, _NETWORK), from the config file, or from the web page.")
    ap.add_argument("--rpc-url", dest="rpc_url", help="node RPC address (default http://127.0.0.1:8332/ for mainnet)")
    ap.add_argument("--rpc-user", dest="rpc_user", help="rpcuser from bitcoin.conf (otherwise the .cookie is used)")
    ap.add_argument("--rpc-password", dest="rpc_password", help="rpcpassword from bitcoin.conf")
    ap.add_argument("--cookie", help="path of the node's .cookie file")
    ap.add_argument("--datadir", help="node data directory, used to find the .cookie (default: the standard one for your OS)")
    ap.add_argument("--network", choices=list(DEFAULT_PORTS), help="main, test, testnet4, signet or regtest (default: detected)")
    ap.add_argument("--config", help="settings file (default: explorer.conf next to this script if present, "
                                       "otherwise in your user settings folder)")
    ap.add_argument("--host", default="127.0.0.1", help="address to listen on (default 127.0.0.1 = only this computer)")
    ap.add_argument("--port", type=int, default=8080, help="web page port (default 8080)")
    ap.add_argument("--demo", action="store_true", help="use a fake mempool, no node needed")
    ap.add_argument("--no-browser", action="store_true", help="don't open the browser at start")
    ap.add_argument("--install", action="store_true", help="add a Mempool Explorer icon to your apps menu, then exit")
    ap.add_argument("--autostart", action="store_true", help="with --install: also start it (in the background) at login")
    ap.add_argument("--uninstall", action="store_true", help="remove the icon and the start-at-login entry, then exit")
    ap.add_argument("--version", action="version", version=f"Mempool Explorer {__version__}")
    a = ap.parse_args()
    a.config = a.config or default_config()

    if sys.stdout is None or sys.stderr is None:        # started without a console (pythonw, app icon)
        os.makedirs(app_dir(), exist_ok=True)
        sys.stdout = sys.stderr = open(os.path.join(app_dir(), "explorer.log"), "a", encoding="utf-8", buffering=1)
    if a.install or a.uninstall:
        st = install(menu=a.install, autostart=a.install and a.autostart, port=a.port, config=a.config)
        print(("Installed: " + st["menu_path"] + (" + start at login" if st["autostart"] else "")) if a.install else "Removed.")
        return
    url = f"http://127.0.0.1:{a.port}/"
    if a.host in ("127.0.0.1", "localhost", "0.0.0.0") and already_running(a.port):
        print(f"Mempool Explorer is already running: {url}")
        if not a.no_browser:
            webbrowser.open(url)
        return

    app = {"token": secrets.token_hex(16), "demo": a.demo, "config_path": os.path.abspath(a.config), "port": a.port}
    if a.demo:
        app["settings"] = {"rpc_url": "demo", "network": "main"}
        rpc = FakeRPC()
    else:
        app["settings"] = load_settings(a, app["config_path"])
        rpc = make_rpc(app["settings"])
    mp = Mempool(rpc)
    if not a.demo:
        s = app["settings"]
        how = f"user {s['rpc_user']}" if s.get("rpc_user") else f"cookie {s.get('cookie')}"
        print(f"Node: {s['rpc_url']} ({how})")
        try:
            mp.connect()
            print(f"Connected: {mp.chain} · {mp.node or ''}")
        except Exception as e:
            print(f"Not connected yet: {e}\nOpen the page and use Settings, or see --help. I'll keep retrying.")
    mp.start()
    if a.host not in ("127.0.0.1", "localhost", "::1"):
        print("WARNING: listening on a network address. Anyone who can reach this port can see your mempool and "
              "change the node connection settings. Use only on a trusted network.")
    try:
        srv = ThreadingHTTPServer((a.host, a.port), make_handler(mp, app))
    except OSError as e:
        print(f"Cannot use port {a.port}: {e}. Another program is using it: try --port 8090.")
        sys.exit(1)
    print(f"Mempool Explorer {__version__} on {url}  (settings: {app['config_path']})")
    if not a.no_browser:
        threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
