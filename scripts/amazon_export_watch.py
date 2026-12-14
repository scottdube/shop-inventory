"""Watch ~/Downloads for a new Amazon order-history export; remind when one is due.  LAPTOP.

    python3 -I scripts/amazon_export_watch.py check      # what the daily task runs
    python3 -I scripts/amazon_export_watch.py status     # state, no side effects

Prints ONE line of JSON and exits 0; the scheduled task "Amazon export watch (daily)"
emails Scott only when "status" is not "quiet":

  new_export  a "Your Orders*" folder or zip appeared in ~/Downloads. Its
              "Your Amazon Orders" folder is copied to ~/Documents/amazon-exports/
              export-<stamp>/ and amazon_export.py candidates has been run on it;
              "summary" is that run's count line, "decisions" the file it wrote.
  remind      no export processed for REMIND_DAYS. Once per gap, not daily.
  error       something failed; "error" says what. Nothing half-written is recorded
              as seen, so the next run retries.
  quiet       nothing to say.

Why not Playwright or IFTTT to fetch the export: driving amazon.com is what the
2026-12-05 block stops, the account holds payment methods, and the download link
needs a signed-in session. So a person requests and downloads (two minutes every
couple of weeks) and everything after the zip lands is automatic.

PRIVACY: the export holds addresses and payment types. The copy and the decisions
file live in ~/Documents/amazon-exports, never in this (public) repo, and this
script prints counts and file paths only, never an order line, so nothing personal
goes into the email.
"""
import csv
import datetime
import json
import os
import shutil
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS = os.path.expanduser("~/Downloads")
OUT_DIR = os.path.expanduser("~/Documents/amazon-exports")
STATE = os.path.join(OUT_DIR, "watch-state.json")
REMIND_DAYS = 14
OVERLAP_DAYS = 7          # next --since = newest order in this export minus this
CSV_NAME = "Order History.csv"
ORDERS_DIR = "Your Amazon Orders"


def now():
    return datetime.datetime.now().replace(microsecond=0)


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    # First run, 2026-12-14: the two exports already in Downloads were imported by
    # hand that day (PO-0320..0330), so they are baseline, not new.
    seen = {}
    for name in os.listdir(DOWNLOADS):
        if name.startswith("Your Orders"):
            p = os.path.join(DOWNLOADS, name)
            seen[name] = os.path.getmtime(p)
    return {"seen": seen, "last_export_at": "2026-12-14T12:00:00", "since": "2026-12-07",
            "reminded_for": None, "history": []}


def save_state(st):
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), indent=1)
    os.replace(tmp, STATE)


def find_csv(root):
    for dirpath, _dirs, files in os.walk(root):
        if CSV_NAME in files and os.path.basename(dirpath) == ORDERS_DIR:
            return os.path.join(dirpath, CSV_NAME)
    return None


def zip_has_orders(path):
    try:
        with zipfile.ZipFile(path) as z:
            return any(n.endswith(f"{ORDERS_DIR}/{CSV_NAME}") for n in z.namelist())
    except zipfile.BadZipFile:
        return False


def new_candidates(st):
    out = []
    for name in sorted(os.listdir(DOWNLOADS)):
        if not name.startswith("Your Orders"):
            continue
        p = os.path.join(DOWNLOADS, name)
        mt = os.path.getmtime(p)
        if st["seen"].get(name) == mt:
            continue
        if os.path.isdir(p) and find_csv(p):
            out.append((name, p, mt, "dir"))
        elif name.endswith(".zip") and zip_has_orders(p):
            out.append((name, p, mt, "zip"))
    return out


def stage(name, path, kind):
    """Copy only the orders folder out of Downloads into a dated export dir."""
    dest = os.path.join(OUT_DIR, "export-" + now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(dest)
    if kind == "dir":
        src = os.path.dirname(find_csv(path))
        shutil.copytree(src, os.path.join(dest, ORDERS_DIR))
    else:
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                parts = n.split("/")
                if ORDERS_DIR not in parts or ".." in parts or n.startswith("/"):
                    continue
                rel = "/".join(parts[parts.index(ORDERS_DIR):])
                target = os.path.join(dest, rel)
                if n.endswith("/"):
                    os.makedirs(target, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(n) as fsrc, open(target, "wb") as fdst:
                    shutil.copyfileobj(fsrc, fdst)
    csv_path = find_csv(dest)
    if not csv_path:
        raise RuntimeError(f"{name}: no {ORDERS_DIR}/{CSV_NAME} after copying")
    return dest, csv_path


def newest_order_date(csv_path):
    best = ""
    with open(csv_path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            best = max(best, (r.get("Order Date") or "")[:10])
    return best


def decisions_path():
    base = os.path.join(OUT_DIR, f"decisions-{datetime.date.today().isoformat()}")
    p, n = base + ".json", 2
    while os.path.exists(p):          # never overwrite a decisions file already acted on
        p, n = f"{base}-{n}.json", n + 1
    return p


def carry_earlier_outs(out):
    """An order already decided "out" in an earlier decisions file never gets a PO, so
    candidates offers it again every time. Mark it out here so it is not re-asked."""
    import glob
    outs = {}
    for f in sorted(glob.glob(os.path.join(OUT_DIR, "decisions-*.json"))):
        if os.path.abspath(f) == os.path.abspath(out):
            continue
        try:
            for o in json.load(open(f)).get("orders", []):
                if o.get("action") == "out":
                    outs[o["order"]] = os.path.basename(f)
        except (ValueError, KeyError):
            continue
    d = json.load(open(out))
    n = 0
    for o in d["orders"]:
        if o["action"] != "out" and o["order"] in outs:
            o["action"], o["why"], n = "out", f"declined earlier ({outs[o['order']]})", n + 1
    json.dump(d, open(out, "w"), indent=1)
    return d, n


def check(st):
    cands = new_candidates(st)
    if cands:
        name, path, mt, kind = cands[-1]          # newest name sorts last ("Your Orders-3")
        dest, csv_path = stage(name, path, kind)
        out = decisions_path()
        r = subprocess.run([sys.executable, "-I", os.path.join(REPO, "scripts", "amazon_export.py"),
                            "candidates", os.path.dirname(csv_path), "--since", st["since"],
                            "--out", out], capture_output=True, text=True, timeout=600)
        if r.returncode != 0 or not os.path.exists(out):
            shutil.rmtree(dest, ignore_errors=True)
            tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no output"]
            raise RuntimeError(f"amazon_export.py candidates failed: {tail[0][:200]}")
        summary = next((ln for ln in r.stdout.splitlines() if " orders since " in ln), "").strip()
        d, carried = carry_earlier_outs(out)
        undecided = sum(1 for o in d["orders"] if o["action"] == "?")
        newest = newest_order_date(csv_path)
        for c in cands:                           # older duplicates are seen too
            st["seen"][c[0]] = c[2]
        used_since = st["since"]
        if newest:
            st["since"] = (datetime.date.fromisoformat(newest)
                           - datetime.timedelta(days=OVERLAP_DAYS)).isoformat()
        st["last_export_at"] = now().isoformat()
        st["reminded_for"] = None
        st["history"].append({"at": st["last_export_at"], "from": name, "staged": dest,
                              "decisions": out, "since": used_since, "summary": summary})
        save_state(st)
        return {"status": "new_export", "from": name, "summary": summary,
                "orders": len(d["orders"]), "needs_a_decision": undecided,
                "declined_earlier": carried,
                "price_fills": len(d["fill_prices"]), "decisions": out,
                "next_since": st["since"]}
    age = (now() - datetime.datetime.fromisoformat(st["last_export_at"])).days
    if age >= REMIND_DAYS and st["reminded_for"] != st["last_export_at"]:
        st["reminded_for"] = st["last_export_at"]
        save_state(st)
        return {"status": "remind", "days_since_last_export": age}
    save_state(st)
    return {"status": "quiet", "days_since_last_export": age}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    try:
        st = load_state()
        if cmd == "check":
            res = check(st)
        elif cmd == "status":
            res = {"status": "state", "last_export_at": st["last_export_at"], "since": st["since"],
                   "reminded_for": st["reminded_for"], "pending_new": [c[0] for c in new_candidates(st)]}
        else:
            sys.exit(__doc__)
    except Exception as e:                        # the task emails this; never a traceback dump
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"[:300]}
    print(json.dumps(res))


if __name__ == "__main__":
    main()
