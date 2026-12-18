import json
import os

FAILED = object()
KINDS = ("add", "remove", "update")
FIELDS = {"id", "kind", "amount", "tags"}


def no_constant(_):
    raise ValueError("not json")


def parse(text):
    try:
        return json.loads(text, parse_constant=no_constant)
    except (ValueError, RecursionError):
        return FAILED


def error(number, code):
    return {"line": number, "status": "error", "code": code}


def good_id(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 32:
        return False
    for ch in value:
        if not ("0" <= ch <= "9" or "A" <= ch <= "Z" or "a" <= ch <= "z"):
            return False
    return True


def good_amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float):
        if not value.is_integer() or not 0 <= value <= 1000000:
            return None
        return int(value)
    return value if 0 <= value <= 1000000 else None


def good_tags(value):
    if not isinstance(value, list) or len(value) > 8:
        return None
    for tag in value:
        if not isinstance(tag, str) or not 1 <= len(tag) <= 16:
            return None
        for ch in tag:
            if ord(ch) > 127:
                return None
    return sorted(set(value))


def judge(number, text, seen):
    value = parse(text)
    if value is FAILED:
        return error(number, "bad_json")
    if not isinstance(value, dict) or set(value) != FIELDS:
        return error(number, "bad_record")
    ident = value["id"]
    if not good_id(ident):
        return error(number, "bad_id")
    kind = value["kind"]
    if kind not in KINDS:
        return error(number, "bad_kind")
    amount = good_amount(value["amount"])
    if amount is None:
        return error(number, "bad_amount")
    tags = good_tags(value["tags"])
    if tags is None:
        return error(number, "bad_tags")
    if ident in seen:
        return error(number, "duplicate_id")
    seen.add(ident)
    return {"line": number, "id": ident, "kind": kind, "amount": amount, "tags": tags, "status": "ok"}


def main():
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
