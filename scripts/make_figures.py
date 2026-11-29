"""Regenerate the figures in docs/images from the repository's real data.

Usage (with the virtual environment active):

    pip install -e ".[docs]"
    python scripts/make_figures.py

Every number in the figures is computed here: the benchmark composition comes from
benchmark/answer_key.json; which bugs each layer finds comes from generating the
tests and running them on the safe benchmark modules; test counts and coverage
come from pytest. The only hard-coded data are the Pynguin results, taken from
docs/baseline/pynguin_trial.md (Pynguin lives in a separate environment).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Rectangle

from atg.analyzer import analyze_file
from atg.benchmark import Entry, load_answer_key
from atg.generators.robustness import generate_robustness_tests
from atg.generators.spec import generate_spec_tests

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
OUT = ROOT / "docs" / "images"

# Same list as tests/conftest.py: modules safe to run with generated inputs.
SAFE_MODULES = (
    "date_utils",
    "list_utils",
    "math_utils",
    "search",
    "stats_utils",
    "text_utils",
    "validation",
)
# From docs/baseline/pynguin_trial.md (Pynguin 0.48.0, 4 modules, seed 42, 20 s).
PYNGUIN_TRIED = {"search", "list_utils", "validation", "math_utils"}
PYNGUIN_FOUND: set[str] = set()

# Reference palette (dataviz skill, light mode) and text inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY_LIGHT, GREY_MID = "#e6e6e6", "#b3b3b3"
INK, INK_2 = "#191919", "#666666"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.edgecolor": GREY_MID,
        "axes.labelcolor": INK_2,
        "xtick.color": INK_2,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.dpi": 160,
    }
)

LOGIC_BUG_TR = {
    "wrong_operand": "yanlış işlenen",
    "off_by_one": "bir eksik/fazla",
    "boundary_condition": "sınır durumu",
    "ignored_parameter": "yok sayılan parametre",
    "missing_edge_case": "eksik uç durum",
    "wrong_operator": "yanlış operatör",
    "violated_postcondition": "ihlal edilen son koşul",
}
VULN_TR = {
    "sql_injection": "SQL injection",
    "path_traversal": "path traversal",
    "unsafe_eval": "güvensiz eval",
    "command_injection": "komut enjeksiyonu",
    "resource_exhaustion": "kaynak tüketimi",
}


def title(ax: Axes, text: str, sub: str | None = None) -> None:
    ax.set_title(text, loc="left", fontsize=14, fontweight="bold", color=INK, pad=24 if sub else 12)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=10.5, color=INK_2, va="bottom")


# ---------------------------------------------------------------- data


def run_generated(kind: str, folder: Path) -> dict[str, bool]:
    """Generate `kind` tests for the safe modules, run them, return {test name: failed}."""
    folder.mkdir()
    for name in SAFE_MODULES:
        source = BENCH / "functions" / f"{name}.py"
        shutil.copy(source, folder)
        module = analyze_file(source)
        generated = (
            generate_spec_tests(module) if kind == "spec" else generate_robustness_tests(module)
        )
        if generated.tests:
            (folder / generated.filename).write_text(generated.code, encoding="utf-8")
    (folder / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    report = folder / "report.xml"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            f"--junitxml={report}",
            ".",
        ],
        cwd=folder,
        capture_output=True,
        text=True,
        check=False,
    )
    outcomes: dict[str, bool] = {}
    for case in ET.parse(report).getroot().iter("testcase"):
        failed = case.find("failure") is not None or case.find("error") is not None
        outcomes[case.attrib["name"]] = failed
    return outcomes


def function_of(test_name: str) -> str:
    match = re.match(r"test_(.+?)_(example_\d+|robustness)$", test_name)
    if match is None:
        raise ValueError(f"unexpected generated test name: {test_name}")
    return match.group(1)


def failing_functions(outcomes: dict[str, bool]) -> set[str]:
    return {function_of(name) for name, failed in outcomes.items() if failed}


def suite_stats() -> tuple[Counter[str], int, float]:
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    per_file = Counter(line.split("::")[0] for line in collected.splitlines() if "::" in line)
    with tempfile.TemporaryDirectory() as tmp:
        cov = Path(tmp) / "cov.json"
        subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--cov", f"--cov-report=json:{cov}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        percent = json.loads(cov.read_text(encoding="utf-8"))["totals"]["percent_covered"]
    return per_file, sum(per_file.values()), percent


# ---------------------------------------------------------------- figures


def fig_benchmark(entries: list[Entry]) -> None:
    rows = [
        ("Doğru", BLUE, [e.function for e in entries if e.category == "correct"]),
        (
            "Mantık hatası",
            ORANGE,
            [
                f"{e.function} ({LOGIC_BUG_TR[e.bug_type or '']})"
                for e in entries
                if e.category == "logic_bug"
            ],
        ),
        (
            "Güvenlik açığı",
            AQUA,
            [
                f"{e.function} ({VULN_TR[e.vuln_class or '']})"
                for e in entries
                if e.category == "vulnerability"
            ],
        ),
    ]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    labels = [r[0] for r in rows][::-1]
    counts = [len(r[2]) for r in rows][::-1]
    colors = [r[1] for r in rows][::-1]
    ax.barh(labels, counts, color=colors, height=0.5)
    for y, (count, row) in enumerate(zip(counts, rows[::-1], strict=True)):
        ax.text(count + 0.12, y, str(count), va="center", fontsize=13, fontweight="bold", color=INK)
        members = ", ".join(row[2])
        wrapped = "\n".join(_wrap(members, 70))
        ax.text(count + 0.7, y, wrapped, va="center", fontsize=8.8, color=INK_2)
    ax.set_xlim(0, 22)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=12)
    title(
        ax,
        f"Benchmark: {len(entries)} fonksiyon, doğru cevabı bilinen",
        "Her iddia testlerle kanıtlanıyor: hatalar karşı örnekle, açıklar zararsız bir saldırıyla.",
    )
    fig.tight_layout()
    fig.savefig(OUT / "benchmark.png")
    plt.close(fig)


def _wrap(text: str, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split(" "):
        if len(line) + len(word) + 1 > width and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    return lines


def fig_detection(entries: list[Entry], spec_found: set[str], robust_found: set[str]) -> None:
    bugs = [e for e in entries if e.category == "logic_bug"]
    columns = [
        "Docstring örnekleri\n(atg spec testleri)",
        "Pynguin\n(karşılaştırma aracı)",
        "atg dayanıklılık\n(Hypothesis)",
    ]
    status_color = {"found": BLUE, "missed": GREY_LIGHT, "untried": "white"}
    status_text = {"found": "✓ buldu", "missed": "bulamadı", "untried": "denenmedi"}

    fig, ax = plt.subplots(figsize=(10, 5.6))
    for row, entry in enumerate(bugs):
        statuses = [
            "found" if entry.function in spec_found else "missed",
            ("found" if entry.function in PYNGUIN_FOUND else "missed")
            if entry.module in PYNGUIN_TRIED
            else "untried",
            "found" if entry.function in robust_found else "missed",
        ]
        for col, status in enumerate(statuses):
            y = len(bugs) - 1 - row
            ax.add_patch(
                Rectangle(
                    (col + 0.04, y + 0.06),
                    0.92,
                    0.88,
                    facecolor=status_color[status],
                    edgecolor=GREY_MID if status == "untried" else "white",
                    hatch="///" if status == "untried" else None,
                    linewidth=1,
                )
            )
            ax.text(
                col + 0.5,
                y + 0.5,
                status_text[status],
                ha="center",
                va="center",
                fontsize=10.5,
                color="white" if status == "found" else INK_2,
                fontweight="bold" if status == "found" else "normal",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 2}
                if status == "untried"
                else None,
            )
    ax.set_xlim(0, len(columns))
    ax.set_ylim(0, len(bugs))
    ax.set_xticks([i + 0.5 for i in range(len(columns))], columns, fontsize=10.5, color=INK)
    ax.xaxis.tick_top()
    ax.set_yticks(
        [len(bugs) - 1 - i + 0.5 for i in range(len(bugs))],
        [f"{e.id}  {e.function}\n{LOGIC_BUG_TR[e.bug_type or '']}" for e in bugs],
        fontsize=9.5,
    )
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    found = len(robust_found & {e.function for e in bugs})
    fig.subplots_adjust(left=0.2, right=0.98, top=0.76, bottom=0.03)
    fig.text(
        0.02,
        0.965,
        f"Saklı 7 mantık hatasından {found}'si şimdiden bulunuyor",
        fontsize=14,
        fontweight="bold",
        color=INK,
        va="top",
    )
    fig.text(
        0.02,
        0.91,
        "Çöken hatalar dayanıklılık testinde yakalanıyor; yanlış değer döndürenler Aşama 3'ün işi.",
        fontsize=10.5,
        color=INK_2,
        va="top",
    )
    fig.savefig(OUT / "hata_tespiti.png")
    plt.close(fig)


def fig_progress() -> None:
    phases = [
        ("Aşama 1  Temel", 4, 4, "iskelet, benchmark, Pynguin denemesi, literatür"),
        (
            "Aşama 2  Çalışan ilk sürüm",
            3,
            5,
            "analyzer ✓  spec ✓  dayanıklılık ✓  runner  rapor/atg run",
        ),
        ("Aşama 3  Derinlik", 0, 4, "güvenlik testleri, Bandit, mutation testing, LLM"),
        ("Aşama 4  Değerlendirme", 0, 3, "karşılaştırma, ölçümler, rapor ve sunum"),
    ]
    fig, ax = plt.subplots(figsize=(11, 3.9))
    for y, (_name, done, total, detail) in enumerate(phases[::-1]):
        ax.barh(y, 1, color=GREY_LIGHT, height=0.42)
        if done:
            ax.barh(y, done / total, color=BLUE, height=0.42)
        ax.text(
            1.02,
            y + 0.02,
            f"{done}/{total} adım",
            va="center",
            fontsize=11,
            fontweight="bold",
            color=INK,
        )
        ax.text(0, y - 0.38, detail, va="center", fontsize=8.8, color=INK_2)
    ax.set_yticks(range(len(phases)), [p[0] for p in phases[::-1]], fontsize=11)
    ax.set_xlim(0, 1.18)
    ax.set_ylim(-0.7, len(phases) - 0.5)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    title(
        ax,
        "İlerleme: Aşama 1 tamam, Aşama 2'nin 3/5 adımı bitti",
        "Durum: 30 Kasım 2026 ara değerlendirme.",
    )
    fig.tight_layout()
    fig.savefig(OUT / "ilerleme.png")
    plt.close(fig)


def fig_tests(per_file: Counter[str], total: int, coverage: float) -> None:
    names = {
        "tests/test_robustness_generator.py": "Dayanıklılık üreticisi",
        "tests/test_benchmark_ground_truth.py": "Benchmark doğruluğu",
        "tests/test_analyzer.py": "Analyzer",
        "tests/test_spec_generator.py": "Spec üreticisi",
        "tests/test_answer_key_loader.py": "Cevap anahtarı okuyucu",
        "tests/test_cli.py": "Komut satırı (genel)",
        "tests/test_cli_generate.py": "atg generate",
        "tests/test_doctor.py": "atg doctor",
    }
    items = sorted(per_file.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(10, 4.8))
    labels = [names.get(path, path) for path, _ in items]
    values = [count for _, count in items]
    ax.barh(labels, values, color=BLUE, height=0.55)
    for y, value in enumerate(values):
        ax.text(value + 0.6, y, str(value), va="center", fontsize=10.5, color=INK)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    title(
        ax,
        f"{total} otomatik test, kod kapsamı %{coverage:.0f}",
        "Projenin kendi testleri: her commit öncesi ruff + mypy, "
        "her push öncesi testler çalışıyor.",
    )
    fig.tight_layout()
    fig.savefig(OUT / "testler.png")
    plt.close(fig)


def fig_terminal(name: str, heading: str, text: str) -> None:
    lines = text.rstrip("\n").splitlines()
    height = 0.6 + 0.24 * len(lines)
    fig = plt.figure(figsize=(11, height))
    fig.patch.set_facecolor("#1e1e1e")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_axis_off()
    ax.set_facecolor("#1e1e1e")
    ax.text(
        0.015,
        1 - 0.22 / height,
        heading,
        color="#9c9c9c",
        fontsize=9.5,
        family="DejaVu Sans",
        va="top",
    )
    for i, line in enumerate(lines):
        color = "#efefef"
        if line.startswith("$"):
            color = "#7fd3ff"
        elif "FAILED" in line or "ZeroDivisionError" in line or "failed" in line:
            color = "#ff8a80"
        elif "passed" in line or "full type hints" in line:
            color = "#9be59b"
        ax.text(
            0.015,
            1 - (0.5 + 0.24 * i) / height,
            line,
            color=color,
            fontsize=10,
            family="DejaVu Sans Mono",
            va="top",
        )
    fig.savefig(OUT / name, facecolor="#1e1e1e")
    plt.close(fig)


def terminal_outputs(tmp: Path) -> None:
    analyze = subprocess.run(
        [sys.executable, "-m", "atg", "analyze", "benchmark/functions/math_utils.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    fig_terminal(
        "terminal_analyze.png",
        "atg analyze: kod çalıştırılmadan çıkarılan bilgi",
        "$ atg analyze benchmark/functions/math_utils.py\n" + analyze,
    )

    folder = tmp / "demo"
    folder.mkdir()
    for name in ("math_utils", "stats_utils"):
        source = BENCH / "functions" / f"{name}.py"
        shutil.copy(source, folder)
        robust = generate_robustness_tests(analyze_file(source))
        (folder / robust.filename).write_text(robust.code, encoding="utf-8")
    (folder / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "."],
        cwd=folder,
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    body = ["$ pytest   # math_utils ve stats_utils için üretilen dayanıklılık testleri", ""]
    cases = re.findall(r"Failing test case: (\w+)\((.*?)\)\n", run.replace("\nE ", "\n"), re.S)
    errors = [line[1:].strip() for line in run.splitlines() if re.match(r"E\s+\w+Error:", line)]
    for (test, args), error in zip(cases, errors, strict=True):
        cleaned = " ".join(part.strip() for part in args.split("\n") if part.strip()).rstrip(",")
        body.append(f"{test}({cleaned})")
        body.append(f"    -> {error}")
    body.append("")
    body += [
        line
        for line in run.splitlines()
        if line.startswith("FAILED") or re.match(r"\d+ failed", line)
    ]
    fig_terminal(
        "terminal_hypothesis.png", "Hypothesis'in bulduğu en küçük hatalı girdiler", "\n".join(body)
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    entries = load_answer_key(BENCH / "answer_key.json")
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        spec = run_generated("spec", tmp / "spec")
        robust = run_generated("robustness", tmp / "robust")
        terminal_outputs(tmp)
    spec_found, robust_found = failing_functions(spec), failing_functions(robust)
    correct = {e.function for e in entries if e.category == "correct"}
    print(f"spec tests: {len(spec)}, failing functions: {sorted(spec_found)}")
    print(f"robustness tests: {len(robust)}, failing functions: {sorted(robust_found)}")
    print(f"false alarms on correct functions: {sorted((spec_found | robust_found) & correct)}")

    fig_benchmark(entries)
    fig_detection(entries, spec_found, robust_found)
    fig_progress()
    per_file, total, coverage = suite_stats()
    print(f"suite: {total} tests, coverage {coverage:.1f}%")
    fig_tests(per_file, total, coverage)
    print(f"figures written to {OUT}")


if __name__ == "__main__":
    main()
