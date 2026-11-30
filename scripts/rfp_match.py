"""Deterministic question-to-library matcher for the responding-to-rfps skill.

Usage: python -B rfp_match.py QUESTIONS_FILE LIBRARY_FILE [YYYY-MM-DD]
Read-only. Stdlib only. Prints JSON triage (leads, not final answers) to stdout.
The optional date is "today" for expiry checks (defaults to the system date).
Exit codes: 0 ok, 2 guard failure (message on stderr, fail closed).
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "patterns.json"


class GuardError(Exception):
    """Raised for any invalid input; the CLI maps it to exit code 2."""


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _str_list(cfg, key):
    val = cfg.get(key)
    if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
        raise GuardError("pattern key %r must be a list of strings" % key)
    return val


def validate_config(cfg):
    """Check every key and type of the pattern data; raise GuardError on any problem."""
    try:
        if not isinstance(cfg, dict):
            raise GuardError("pattern data must be a JSON object")
        for key in ("question_line", "library_heading", "library_field"):
            if not isinstance(cfg.get(key), str):
                raise GuardError("pattern key %r must be a string" % key)
            if re.compile(cfg[key]).groups < 2:
                raise GuardError("pattern key %r needs two capture groups" % key)
        th = cfg.get("thresholds")
        if not isinstance(th, dict):
            raise GuardError("thresholds must be an object")
        for key in ("match", "partial"):
            if not _is_num(th.get(key)):
                raise GuardError("threshold %r must be a number" % key)
        if not (0 <= th["partial"] <= th["match"] <= 1):
            raise GuardError("thresholds must satisfy 0 <= partial <= match <= 1")
        mb = th.get("max_bytes")
        if not isinstance(mb, int) or isinstance(mb, bool) or mb <= 0:
            raise GuardError("max_bytes must be a positive integer")
        _str_list(cfg, "stopwords")
        _str_list(cfg, "approved_statuses")
        cps = cfg.get("hidden_codepoints")
        if not isinstance(cps, list) or not all(
                isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 0x10FFFF for n in cps):
            raise GuardError("hidden_codepoints must be a list of code points")
        for rx in _str_list(cfg, "injection"):
            re.compile(rx)
        risk = cfg.get("risk")
        if not isinstance(risk, list):
            raise GuardError("risk must be a list")
        for item in risk:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) \
                    or not isinstance(item.get("regex"), str):
                raise GuardError("each risk item needs string id and regex")
            re.compile(item["regex"])
    except (TypeError, AttributeError, KeyError, ValueError, OverflowError, re.error) as exc:
        raise GuardError("pattern data invalid: %s" % exc)
    return cfg


def load_config():
    try:
        cfg = json.loads(DATA.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GuardError("pattern data unreadable: %s" % exc)
    return validate_config(cfg)


DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_date(text):
    """Strict YYYY-MM-DD only (no compact or week forms)."""
    if not DATE_RX.fullmatch(text):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(text)

def check_raw(raw):
    """Validate raw bytes and return decoded text."""
    if b"\x00" in raw:
        raise GuardError("binary input rejected")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise GuardError("input is not valid UTF-8")
    if not text.strip():
        raise GuardError("input is empty")
    return text


def read_text(arg, max_bytes):
    path = Path(arg)
    if not path.is_file():
        raise GuardError("path is missing or not a regular file: %s" % path.name)
    try:
        if path.stat().st_size > max_bytes:
            raise GuardError("input larger than %d bytes; split it" % max_bytes)
        return check_raw(path.read_bytes())
    except OSError as exc:
        raise GuardError("cannot read %s: %s" % (path.name, exc.__class__.__name__))


def tokens(text, stop):
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if len(w) < 3 or w in stop:
            continue
        out.add(w[:-1] if len(w) > 3 and w.endswith("s") else w)
    return out


def parse_questions(text, cfg):
    qs = []
    rx = re.compile(cfg["question_line"])
    for line in text.splitlines():
        m = rx.match(line)
        if m:
            qs.append({"id": m.group(1), "text": m.group(2).strip()})
        elif qs and line.strip():
            qs[-1]["text"] += " " + line.strip()
    return qs


def parse_library(text, cfg):
    entries = []
    head = re.compile(cfg["library_heading"])
    field = re.compile(cfg["library_field"], re.I)
    cur = key = None
    for line in text.splitlines():
        h = head.match(line)
        if h:
            cur = {"id": h.group(1), "title": h.group(2).strip()}
            entries.append(cur)
            key = None
            continue
        if cur is None:
            continue
        f = field.match(line)
        if f:
            key = f.group(1).lower()
            cur[key] = f.group(2).strip()
        elif key and line.strip():
            cur[key] += " " + line.strip()
    return entries


def injection_hits(text, cfg):
    hits = []
    if any(chr(n) in text for n in cfg["hidden_codepoints"]):
        hits.append("hidden-characters")
    for i, rx in enumerate(cfg["injection"]):
        if re.search(rx, text):
            hits.append("directive-%d" % i)
    return hits


def entry_problems(entry, today, cfg):
    """Reasons an entry may not be used verbatim (empty list means usable)."""
    problems = []
    if entry.get("status", "").lower() not in cfg["approved_statuses"]:
        problems.append("not-approved")
    if not entry.get("source"):
        problems.append("no-source")
    if not entry.get("answer"):
        problems.append("no-answer")
    exp = entry.get("expires")
    if exp:
        try:
            if parse_date(exp) < today:
                problems.append("expired")
        except ValueError:
            problems.append("bad-expiry-date")
    else:
        problems.append("no-expiry")
    return problems


def score(qtok, entry, stop):
    etok = tokens(entry["title"] + " " + entry.get("keywords", ""), stop)
    if not qtok or not etok:
        return 0.0
    return round(len(qtok & etok) / len(etok), 2)


def triage(questions, entries, today, cfg):
    stop = set(cfg["stopwords"])
    th = cfg["thresholds"]
    rows = []
    for q in questions:
        row = {"id": q["id"], "question": q["text"][:200], "flags": []}
        qtok = tokens(q["text"], stop)
        best, best_s = None, 0.0
        for e in entries:
            s = score(qtok, e, stop)
            if s > best_s:
                best, best_s = e, s
        row["score"] = best_s
        row["flags"] = [r["id"] for r in cfg["risk"] if re.search(r["regex"], q["text"])]
        if best is None or best_s < th["partial"]:
            row.update(status="GAP", entry=None)
        else:
            probs = entry_problems(best, today, cfg)
            row["entry"] = best["id"]
            row["flags"] += probs
            if probs:
                row["status"] = "SME_REVIEW"
            elif best_s >= th["match"]:
                row["status"] = "MATCH"
            else:
                row["status"] = "PARTIAL"
        inj = injection_hits(q["text"], cfg)
        if inj:
            # A pattern hit is only a lead: the model confirms it before quarantining.
            row["candidate_status"] = row["status"]
            row["status"] = "INJECTION_LEAD"
            row["rules"] = inj
        rows.append(row)
    return rows


def run(questions_text, library_text, today, cfg):
    qs = parse_questions(questions_text, cfg)
    if not qs:
        raise GuardError("no numbered questions found")
    lib = parse_library(library_text, cfg)
    if not lib:
        raise GuardError("no library entries found")
    rows = triage(qs, lib, today, cfg)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"questions": len(rows), "counts": counts, "rows": rows}


def main(argv):
    try:
        if len(argv) not in (2, 3):
            raise GuardError("usage: rfp_match.py QUESTIONS LIBRARY [YYYY-MM-DD]")
        cfg = load_config()
        limit = cfg["thresholds"]["max_bytes"]
        try:
            today = parse_date(argv[2]) if len(argv) == 3 else date.today()
        except ValueError:
            raise GuardError("date must be YYYY-MM-DD")
        result = run(read_text(argv[0], limit), read_text(argv[1], limit), today, cfg)
    except GuardError as exc:
        sys.stderr.write("GUARD: %s\n" % exc)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
