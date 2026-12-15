# dev-template-engine

Minimal sandboxed Jinja-like template compiler supporting filters, loops with `loop` metadata, conditionals, and strict undefined errors. Written in Python for developer tooling, ASTs, code generators, and linters, it runs locally and its test suite is fully testable offline.

## Problem

Small config/codegen templates should not need a full engine. This one compiles `{{ expr | filter }}`, `{% for %}`, and `{% if %}` with strict undefineds and no private-attribute access.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Render a template with JSON context:

```bash
dev-template-engine page.j2 --context ctx.json
```

3. HTML-escape output values:

```bash
dev-template-engine page.j2 --context ctx.json --escape-html
```

## Architecture

Expressions resolve dotted names through scope dicts (private `_`-attributes are blocked). Filters: upper, lower, length, join, default, round. Loops expose `loop.index/first/last`. Unknown names raise `UndefinedError` instead of rendering blank.

## Usage

```python
from dev_template_engine import render

print(render("Hello {{ name }}", {"name": "Ada"}))
```

CLI flags: positional `template`, `--context PATH`, `--escape-html`, and `--output/-o`.

## License

Apache-2.0. See [LICENSE](LICENSE).
