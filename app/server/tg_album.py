"""Telegram delivery for finished app jobs: a text summary, then one photo album (sendMediaGroup, <= 10 per album).

Bot tokens and chat ids come from the tg-direct registry (never stored or printed here):
  $TG_REGISTRY, else ~/.claude/skills/tg-direct/tg-direct.sh, else /root/skills/tg-direct/tg-direct.sh
CLI (for manual sends):  python tg_album.py <bot> <chat> <text-file|-> <title> img1 [img2 ...]
"""
import json, os, re, sys, time, urllib.request, uuid
from pathlib import Path


def _registry():
    for p in (os.environ.get("TG_REGISTRY"), Path.home() / ".claude/skills/tg-direct/tg-direct.sh", "/root/skills/tg-direct/tg-direct.sh"):
        if p and Path(p).exists():
            return Path(p).read_text()
    raise FileNotFoundError("tg-direct registry not found")


def _reg(text, name, key):
    block = re.search(r"declare -A %s=\((.*?)\n\)" % name, text, re.S).group(1)
    m = re.search(r"\[%s\]=\"([^\"]+)\"" % re.escape(key), block)
    return m.group(1) if m else key


def _call(tok, method, fields, files=()):
    b = uuid.uuid4().hex; body = bytearray()
    for k, v in fields.items():
        body += f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    for name, path in files:
        ctype = "image/jpeg" if str(path).lower().endswith((".jpg", ".jpeg")) else "image/png"
        body += f"--{b}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{Path(path).name}\"\r\nContent-Type: {ctype}\r\n\r\n".encode()
        body += Path(path).read_bytes() + b"\r\n"
    body += f"--{b}--\r\n".encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/{method}", bytes(body),
                                 {"Content-Type": f"multipart/form-data; boundary={b}"})
    last = None
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=180))
        except Exception as e:                      # 429 / network: back off; never print the token
            last = str(e).replace(tok, "<TOKEN>"); time.sleep(5 + attempt * 10)
    raise RuntimeError(f"telegram {method} failed: {last}")


def send(bot, chat, text, title, images):
    reg = _registry(); tok, cid = _reg(reg, "BOTS", bot), _reg(reg, "CHATS", chat)
    out = []
    for i in range(0, len(text or ""), 4000):
        out.append(_call(tok, "sendMessage", {"chat_id": cid, "text": text[i:i + 4000]}).get("ok"))
    imgs = [str(p) for p in images if Path(p).exists() and Path(p).stat().st_size < 10_000_000]
    for i in range(0, len(imgs), 10):
        chunk = imgs[i:i + 10]
        if len(chunk) == 1:
            r = _call(tok, "sendPhoto", {"chat_id": cid, "caption": title[:1000]}, [("photo", chunk[0])])
        else:
            media = [{"type": "photo", "media": f"attach://f{j}", **({"caption": title[:1000]} if j == 0 else {})} for j in range(len(chunk))]
            r = _call(tok, "sendMediaGroup", {"chat_id": cid, "media": json.dumps(media)}, [(f"f{j}", c) for j, c in enumerate(chunk)])
        out.append(r.get("ok")); time.sleep(2)
    return out


if __name__ == "__main__":
    bot, chat, textf, title, *imgs = sys.argv[1:]
    print(send(bot, chat, "" if textf == "-" else Path(textf).read_text(), title, imgs))
