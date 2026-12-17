"""Small KeyValues3 text parser for the generated .vdata snapshots."""

from __future__ import annotations

import re


class KV3Error(Exception):
    pass


TOKEN = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<comment><!--.*?-->)
  | (?P<string>"(?:\\.|[^"\\])*")
  | (?P<number>-?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)
  | (?P<ident>[A-Za-z_][A-Za-z0-9_\.]*)
  | (?P<punct>[{}\[\]=:,()])
  | (?P<other>.)
    """,
    re.S | re.X,
)


def tokenize(text: str) -> list[tuple[str, str]]:
    pos = 0
    out: list[tuple[str, str]] = []
    n = len(text)
    while pos < n:
        match = TOKEN.match(text, pos)
        if not match:
            raise KV3Error("no token at %d" % pos)
        pos = match.end()
        kind = match.lastgroup
        if kind in ("ws", "comment"):
            continue
        value = match.group(kind)
        if kind == "string":
            value = bytes(value[1:-1], "utf-8").decode("unicode_escape")
        out.append((kind, value))
    return out


class Parser:
    def __init__(self, tokens: list[tuple[str, str]]):
        self.t = tokens
        self.i = 0

    def peek(self, offset: int = 0) -> tuple[str | None, str | None]:
        index = self.i + offset
        return self.t[index] if index < len(self.t) else (None, None)

    def take(self) -> tuple[str | None, str | None]:
        token = self.peek()
        self.i += 1
        return token

    def parse_value(self):
        kind, value = self.peek()
        if kind == "string":
            self.take()
            return value
        if kind == "number":
            self.take()
            try:
                return int(value) if re.fullmatch(r"-?\d+", value or "") else float(value)
            except ValueError:
                return value
        if kind == "ident":
            # Tag form: tag:value or tag: { ... }.
            if self.peek(1)[1] == ":":
                self.take()
                self.take()
                return self.parse_value()
            self.take()
            return value
        if value == "[":
            self.take()
            items = []
            while True:
                next_kind, next_value = self.peek()
                if next_value == "]":
                    self.take()
                    return items
                if next_kind is None:
                    raise KV3Error("unterminated array")
                items.append(self.parse_value())
                if self.peek()[1] == ",":
                    self.take()
        if value == "{":
            self.take()
            obj = {}
            while True:
                key_kind, key_value = self.peek()
                if key_value == "}":
                    self.take()
                    return obj
                if key_kind is None:
                    raise KV3Error("unterminated object")
                if key_kind not in ("ident", "string", "number"):
                    raise KV3Error("bad key %r at token %d" % (key_value, self.i))
                key = str(key_value)
                self.take()
                if self.peek()[1] != "=":
                    raise KV3Error(
                        "expected = after key %r at token %d, got %r"
                        % (key, self.i, self.peek())
                    )
                self.take()
                obj[key] = self.parse_value()
            return obj
        raise KV3Error("unexpected token %r at %d" % (value, self.i))


def parse_file(path: str) -> dict:
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    parser = Parser(tokenize(text))
    _kind, value = parser.peek()
    if value != "{":
        raise KV3Error("top-level is not an object: %r" % (value,))
    data = parser.parse_value()
    if parser.i != len(parser.t):
        raise KV3Error(
            "trailing tokens at %d/%d: %r"
            % (parser.i, len(parser.t), parser.t[parser.i:parser.i + 8])
        )
    return data
