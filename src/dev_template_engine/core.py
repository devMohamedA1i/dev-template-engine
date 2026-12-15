"""Minimal sandboxed Jinja-like template engine."""

from __future__ import annotations

import html
import re

TOKEN_RE = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})", re.S)
FOR_RE = re.compile(r"^for\s+(\w+)\s+in\s+(.+)$")
IF_RE = re.compile(r"^if\s+(.+)$")
ELIF_RE = re.compile(r"^elif\s+(.+)$")


class UndefinedError(KeyError):
    pass


def _lookup(expr, scopes):
    parts = expr.strip().split(".")
    head = parts[0]
    value = None
    found = False
    for scope in reversed(scopes):
        if head in scope:
            value = scope[head]
            found = True
            break
    if not found:
        raise UndefinedError(head)
    for part in parts[1:]:
        if part.startswith("_"):
            raise UndefinedError(part)
        if isinstance(value, dict):
            if part not in value:
                raise UndefinedError(expr)
            value = value[part]
        else:
            value = getattr(value, part)
    return value


def _apply_filter(value, spec):
    name, _, arg = spec.partition(":")
    name = name.strip()
    arg = arg.strip().strip("'\"")
    if name == "upper":
        return str(value).upper()
    if name == "lower":
        return str(value).lower()
    if name == "length":
        return len(value)
    if name == "join":
        return arg.join(str(x) for x in value)
    if name == "default":
        return value if value not in (None, "") else arg
    if name == "round":
        return round(float(value), int(arg or 0))
    raise ValueError(f"unknown filter: {name}")


def _eval_expr(expr, scopes):
    pieces = [p.strip() for p in expr.split("|")]
    value = _lookup(pieces[0], scopes)
    for spec in pieces[1:]:
        value = _apply_filter(value, spec)
    return value


def _truthy(expr, scopes):
    expr = expr.strip()
    if expr in {"true", "True"}:
        return True
    if expr in {"false", "False"}:
        return False
    negation = expr.startswith("not ")
    if negation:
        expr = expr[4:].strip()
    value = _eval_expr(expr, scopes)
    return (not value) if negation else bool(value)


def _tokenize(template):
    tokens = []
    for chunk in TOKEN_RE.split(str(template)):
        if not chunk:
            continue
        if chunk.startswith("{{"):
            tokens.append(("expr", chunk[2:-2].strip()))
        elif chunk.startswith("{%"):
            tokens.append(("stmt", chunk[2:-2].strip()))
        elif chunk.startswith("{#"):
            continue
        else:
            tokens.append(("text", chunk))
    return tokens


def _parse(tokens, pos=0, stop=()):
    nodes = []
    while pos < len(tokens):
        kind, value = tokens[pos]
        if kind == "stmt" and value.split()[0] in stop:
            return nodes, pos
        if kind != "stmt":
            nodes.append((kind, value))
            pos += 1
            continue
        head = value.split()[0]
        if head == "for":
            match = FOR_RE.match(value)
            if not match:
                raise ValueError(f"invalid for tag: {value}")
            var, expr = match.groups()
            body, pos = _parse(tokens, pos + 1, stop=("endfor",))
            nodes.append(("for", var, expr.strip(), body))
            pos += 1
            continue
        if head == "if":
            branches = []
            condition = IF_RE.match(value).group(1)
            body, pos = _parse(tokens, pos + 1, stop=("elif", "else", "endif"))
            branches.append((condition, body))
            while pos < len(tokens) and tokens[pos][1].split()[0] == "elif":
                condition = ELIF_RE.match(tokens[pos][1]).group(1)
                body, pos = _parse(tokens, pos + 1, stop=("elif", "else", "endif"))
                branches.append((condition, body))
            if pos < len(tokens) and tokens[pos][1].split()[0] == "else":
                body, pos = _parse(tokens, pos + 1, stop=("endif",))
                branches.append((None, body))
            nodes.append(("if", branches))
            pos += 1
            continue
        raise ValueError(f"unknown tag: {value}")
    if stop:
        raise ValueError(f"unclosed block, expected one of {stop}")
    return nodes, pos


def _render(nodes, scopes, out, escape_html):
    for node in nodes:
        kind = node[0]
        if kind == "text":
            out.append(node[1])
        elif kind == "expr":
            value = _eval_expr(node[1], scopes)
            text = str(value)
            out.append(html.escape(text) if escape_html else text)
        elif kind == "for":
            _, var, expr, body = node
            items = list(_eval_expr(expr, scopes))
            for i, item in enumerate(items):
                scopes.append(
                    {
                        var: item,
                        "loop": {"index": i + 1, "first": i == 0, "last": i == len(items) - 1},
                    }
                )
                _render(body, scopes, out, escape_html)
                scopes.pop()
        elif kind == "if":
            for condition, body in node[1]:
                if condition is None or _truthy(condition, scopes):
                    _render(body, scopes, out, escape_html)
                    break


def render(template, context=None, escape_html=False):
    tokens = _tokenize(template)
    nodes, _ = _parse(tokens)
    out = []
    _render(nodes, [dict(context or {})], out, escape_html)
    return "".join(out)
