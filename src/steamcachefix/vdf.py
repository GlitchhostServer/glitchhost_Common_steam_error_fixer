"""Minimaler Parser für Valves Text-VDF/ACF-Format (ohne Abhängigkeiten)."""
from __future__ import annotations

_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}


def _tokenize(text: str):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif c == "/" and text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
        elif c in "{}":
            yield c
            i += 1
        elif c == '"':
            i += 1
            buf = []
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    buf.append(_ESCAPES.get(text[i + 1], text[i + 1]))
                    i += 2
                else:
                    buf.append(text[i])
                    i += 1
            i += 1
            yield ("s", "".join(buf))
        else:  # unquoted token
            j = i
            while j < n and not text[j].isspace() and text[j] not in '{}"':
                j += 1
            yield ("s", text[i:j])
            i = j


def loads(text: str) -> dict:
    tokens = list(_tokenize(text))
    pos = 0

    def parse_block() -> dict:
        nonlocal pos
        result: dict = {}
        while pos < len(tokens):
            tok = tokens[pos]
            if tok == "}":
                pos += 1
                return result
            if not isinstance(tok, tuple):
                raise ValueError("Unerwartetes Zeichen im VDF")
            key = tok[1]
            pos += 1
            if pos >= len(tokens):
                raise ValueError("Unerwartetes Dateiende im VDF")
            nxt = tokens[pos]
            if nxt == "{":
                pos += 1
                result[key] = parse_block()
            elif isinstance(nxt, tuple):
                result[key] = nxt[1]
                pos += 1
            else:
                raise ValueError("Ungültige VDF-Struktur")
        return result

    return parse_block()


def load(path) -> dict:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return loads(f.read())
