"""JSONL record validator: one RFC 8259 ruling per line, the brief's first failing check wins."""
import json
import os

FAILED = object()
KINDS = ("add", "remove", "update")
FIELDS = {"id", "kind", "amount", "tags"}


def no_constant(_):
    """Reject NaN and Infinity, which json.loads would otherwise accept."""
    raise ValueError("not json")


def parse(text):
    """The decoded JSON value, or FAILED when the line is not RFC 8259."""
    try:
        return json.loads(text, parse_constant=no_constant)
    except (ValueError, RecursionError):
        return FAILED


def error(number, code):
    """The answer line for a rejected line."""
    return {"line": number, "status": "error", "code": code}


def good_id(value):
    """True when value is 1 to 32 ASCII letters or digits."""
    return isinstance(value, str) and 1 <= len(value) <= 32 and value.isascii() and value.isalnum()


def good_amount(value):
    """The amount as an int from 0 to 1000000, or None when it is not a whole number in range."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float):
        if not value.is_integer() or not 0 <= value <= 1000000:
            return None
        return int(value)
    return value if 0 <= value <= 1000000 else None


def good_tags(value):
    """The tags sorted by byte value with repeats removed, or None when the array is bad."""
    if not isinstance(value, list) or len(value) > 8:
        return None
    for tag in value:
        if not isinstance(tag, str) or not 1 <= len(tag) <= 16 or not tag.isascii():
            return None
    return sorted(set(value))


def judge(number, text, seen):
    """The answer for one line, adding its id to seen when it passes."""
    value = parse(text)
    record = value if isinstance(value, dict) and set(value) == FIELDS else None
    ident = record["id"] if record else None
    kind = record["kind"] if record else None
    amount = good_amount(record["amount"]) if record else None
    tags = good_tags(record["tags"]) if record else None
    # the brief's checks, in its order: the first one that fails names the code
    if value is FAILED:
        return error(number, "bad_json")
    if record is None:
        return error(number, "bad_record")
    if not good_id(ident):
        return error(number, "bad_id")
    if kind not in KINDS:
        return error(number, "bad_kind")
    if amount is None:
        return error(number, "bad_amount")
    if tags is None:
        return error(number, "bad_tags")
    if ident in seen:
        return error(number, "duplicate_id")
    seen.add(ident)
    return {"line": number, "id": ident, "kind": kind, "amount": amount, "tags": tags, "status": "ok"}


def main():
    """Read the single .in file in the input directory and write its answers as .out."""
    indir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = next(n for n in os.listdir(indir) if n.endswith(".in"))
    with open(os.path.join(indir, name), "rb") as handle:
        data = handle.read()
    if not data:
        chunks = []
    else:
        if data.endswith(b"\n"):
            data = data[:-1]
        chunks = data.split(b"\n")
    seen = set()
    answers = []
    for number, chunk in enumerate(chunks, 1):
        try:
            text = chunk.decode("utf-8")
        except UnicodeDecodeError:
            answers.append(error(number, "bad_json"))
            continue
        answers.append(judge(number, text, seen))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, name[:-3] + ".out"), "w", encoding="utf-8", newline="\n") as handle:
        for answer in answers:
            handle.write(json.dumps(answer, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
