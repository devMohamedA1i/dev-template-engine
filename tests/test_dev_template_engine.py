import json

import pytest

from dev_template_engine import UndefinedError, render
from dev_template_engine.cli import main


def test_expressions_filters_loops():
    out = render("Hello {{ user.name | upper }}!", {"user": {"name": "ada"}})
    assert out == "Hello ADA!"
    looped = render("{% for x in xs %}{{ loop.index }}:{{ x }} {% endfor %}", {"xs": ["a", "b"]})
    assert looped == "1:a 2:b "


def test_conditionals_and_strict_undefined():
    template = "{% if admin %}A{% elif user %}U{% else %}G{% endif %}"
    assert render(template, {"admin": False, "user": True}) == "U"
    assert render(template, {"admin": False, "user": False}) == "G"
    with pytest.raises(UndefinedError):
        render("{{ missing }}", {})
    with pytest.raises(UndefinedError):
        render("{{ user._secret }}", {"user": {"_secret": 1}})


def test_cli(tmp_path, capsys):
    template = tmp_path / "t.j2"
    template.write_text("Hi {{ name }}")
    context = tmp_path / "ctx.json"
    context.write_text(json.dumps({"name": "Ada"}))
    assert main([str(template), "--context", str(context)]) == 0
    assert capsys.readouterr().out == "Hi Ada"
