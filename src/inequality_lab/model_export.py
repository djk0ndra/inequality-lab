"""Markdown and XeLaTeX emitters over the structured model catalog."""

import json

from . import MODEL_VERSION, RESEARCH_VERSION
from .model_spec import (DYNAMICS, DYNAMICS_NOTE, EQUATIONS, PARAMETERS, SECTIONS, VARIABLES, dictionary,
                         equations_for, paths_for, source_ref, timeline)
from .web_schema import dictionary_headers

ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$",
    "%": r"\%", "&": r"\&", "_": r"\_", "^": r"\textasciicircum{}", "~": r"\textasciitilde{}",
}
MATH_REPLACEMENTS = {"≥": r"\ensuremath{\geq}", "≤": r"\ensuremath{\leq}", "−": r"\ensuremath{-}",
                     "∈": r"\ensuremath{\in}", "∞": r"\ensuremath{\infty}", "…": r"\ldots{}"}


def tex_text(text):
    return "".join(ESCAPES.get(char, MATH_REPLACEMENTS.get(char, char)) for char in str(text))


def md_cell(text):
    return str(text).replace("|", r"\|").replace("\n", " ")


def md_table(headers, rows):
    return ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)] + [
        "| " + " | ".join(map(md_cell, row)) + " |" for row in rows]


def export_model(config, format_):
    snapshot, digest = config.snapshot()
    raw = json.loads(snapshot)
    current = []
    for path, parameter in PARAMETERS.items():
        value = raw
        for part in path.split("."):
            value = value[part]
        current.append((path, json.dumps(value, ensure_ascii=False), parameter["unit"], ", ".join(equations_for(path))))
    if format_ == "md":
        out = ["# Inequality Lab · Математическая модель", "", f"Версия экономики {MODEL_VERSION} · Интерфейс {RESEARCH_VERSION} · {digest}", "", "$$", DYNAMICS, "$$", "", DYNAMICS_NOTE]
        for title, info in SECTIONS.values():
            out.extend(["", f"## {title}", "", info])
        out.extend(["", "## Уравнения и алгоритмы"])
        for eq in EQUATIONS:
            path, line, _ = source_ref(eq)
            out.extend(["", f"### {eq.id} · {eq.title}", "", f"{eq.kind} · {eq.status}", "",
                        "$$", eq.latex, "$$", "", eq.interpretation, "",
                        "Переменные — " + ", ".join(f"{VARIABLES[v].symbol} ({VARIABLES[v].unit})" for v in eq.variables),
                        "", "Параметры — " + (", ".join(paths_for(eq)) or "нет"), "", f"Код — [{path}:{line}](../{path}#L{line})"])
        out.extend(["", "## Словарь", "", *md_table(dictionary_headers, dictionary()),
                    "", "## Последовательность", "", *md_table(("Шаг", "Стадия", "Событие", "Уравнение"), timeline()),
                    "", "## Текущий сценарий", "", *md_table(("Параметр", "Значение", "Единица", "Уравнения"), current)])
        return "\n".join(out) + "\n"
    if format_ != "tex":
        raise ValueError(format_)
    out = [r"\documentclass[11pt]{article}", r"\usepackage[a4paper,margin=20mm]{geometry}",
           r"\usepackage{amsmath,fontspec,longtable,array}", r"\usepackage[unicode]{hyperref}",
           r"\IfFontExistsTF{DejaVu Serif}{\setmainfont{DejaVu Serif}}{\setmainfont{Times New Roman}}",
           r"\setlength{\parskip}{.55em}", r"\setlength{\emergencystretch}{3em}",
           r"\begin{document}", r"\section*{Inequality Lab --- Математическая модель}",
           tex_text(f"Версия экономики {MODEL_VERSION}. Интерфейс {RESEARCH_VERSION}. SHA-256 {digest}"), r"\[" + DYNAMICS + r"\]", tex_text(DYNAMICS_NOTE)]
    for title, info in SECTIONS.values():
        out.extend([r"\section{" + tex_text(title) + "}", tex_text(info)])
    out.append(r"\section{Уравнения и алгоритмы}")
    for eq in EQUATIONS:
        path, line, _ = source_ref(eq)
        out.extend([r"\subsection{" + tex_text(f"{eq.id} · {eq.title}") + "}", tex_text(f"{eq.kind} · {eq.status}"),
                    r"\[" + eq.latex + r"\]", tex_text(eq.interpretation), "",
                    tex_text("Переменные — " + ", ".join(f"{VARIABLES[v].symbol} ({VARIABLES[v].unit})" for v in eq.variables)), "",
                    tex_text("Параметры — " + (", ".join(paths_for(eq)) or "нет")), "", tex_text(f"Код — {path}:{line}")])
    out.append(r"\section{Словарь}")
    for row in dictionary():
        out.extend([r"\paragraph{" + tex_text(f"{row[0]} · {row[1]}") + "}", tex_text(" · ".join(row[2:]))])
    out.append(r"\section{Последовательность}")
    for number, stage, title, eq in timeline():
        out.append(tex_text(f"{number}. {title} ({stage}, {eq})") + r"\par")
    out.append(r"\section{Текущий сценарий}")
    for path, value, unit, links in current:
        out.extend([r"\paragraph{" + tex_text(path) + "}", tex_text(f"{value} · {unit} · {links}")])
    out.append(r"\end{document}")
    return "\n".join(out) + "\n"
