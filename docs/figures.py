"""Draw the figures of the documents from results/*.json -> docs/figures/*.png

    uv run --group docs python docs/figures.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DOCS = Path(__file__).parent
R = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (DOCS.parent / "results").glob("*.json")}
(DOCS / "figures").mkdir(exist_ok=True)
GREEN, GREY, AMBER = "#1aa34f", "#9a9a9a", "#e08a00"
THEMES = {"": {"text": "#1c1c1c", "back": "white"}, "-dark": {"text": "#ffffff", "back": "#121212"}}


def save(fig, name: str) -> None:
    fig.savefig(DOCS / "figures" / f"{name}.png", dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)


def start(columns: int, theme: str, size=(7.3, 2.75), **options):
    t = THEMES[theme]
    plt.rcParams.update({
        "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9, "axes.spines.top": False,
        "axes.spines.right": False, "text.color": t["text"], "axes.labelcolor": t["text"],
        "axes.edgecolor": GREY, "xtick.color": t["text"], "ytick.color": t["text"], "axes.titlesize": 10,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "figure.facecolor": t["back"],
        "axes.facecolor": t["back"], "legend.frameon": False})
    return plt.subplots(1, columns, figsize=size, layout="constrained", **options)


def bars(ax, names, scores, colours, title):
    y = np.arange(len(names))[::-1]
    values = np.array([s["macro_f1"] for s in scores])
    low, high = np.array([s["macro_f1_95"] for s in scores]).T
    ax.barh(y, values, color=colours, height=0.62)
    ax.errorbar(values, y, xerr=[np.maximum(values - low, 0), np.maximum(high - values, 0)], fmt="none",
                ecolor=plt.rcParams["text.color"], elinewidth=1, capsize=2)
    for v, h, k in zip(values, high, y, strict=True):
        ax.text(max(v, h) + 0.015, k, f"{v:.3f}", va="center")
    ax.set(yticks=y, yticklabels=names, xlim=(0, 0.95), title=title, xlabel="macro-F1 on the test, 95% interval")
    ax.tick_params(axis="y", length=0)


for theme in THEMES:
    fig, (a, b) = start(2, theme)
    test, fr = R["category"]["test"], R["french"]["same_texts_in_both_languages"]
    bars(a, ["Most frequent", "Words", "Meaning", "Average"], [test[k] for k in ("B0", "B1", "E5", "B1+E5")],
         [GREY, GREEN, AMBER, GREY], f"English, {R['data']['split']['test']:,} complaints")
    bars(b, ["Words", "Meaning", "Average"], [fr[f"{k}, french"] for k in ("B1", "E5", "B1+E5")],
         [GREEN, AMBER, GREY], "French (translated), 500 complaints")
    save(fig, f"category{theme}")

    fig, (a, b) = start(2, theme)
    short, x = R["search"]["A2_short_questions"], [8, 15, 30]
    for name, label, colour, style in [("BM25 (words)", "words (BM25)", GREEN, "-"),
                                       ("E5, length removed", "meaning, corrected", AMBER, "-"),
                                       ("E5, raw", "meaning, raw", AMBER, ":")]:
        a.plot(range(3), [short[f"{n} words, {name}"]["same_product_at_10"] for n in x], style, marker="o",
               color=colour, label=label)
    a.set(xticks=range(3), xticklabels=x, xlabel="words in the question", ylim=(0.2, 0.75),
          title="Same product in the first 10")
    a.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    a.legend(loc="lower right")
    across = R["search"]["B_find_the_original"]
    for k, (name, label, colour) in enumerate([("BM25 (words)", "words (BM25)", GREEN),
                                               ("E5 vectors (meaning)", "meaning (E5)", AMBER)]):
        values = [across[f"{name}, {q} query"]["recall_at_10"] for q in ("english", "french")]
        drawn = b.bar(np.arange(2) + (k - 0.5) * 0.36, values, 0.34, color=colour, label=label)
        b.bar_label(drawn, [f"{v:.1%}" for v in values], padding=2, fontsize=8)
    b.set(xticks=range(2), xticklabels=["English question", "French question"], ylim=(0, 1.32),
          title="Original found in the first 10")
    b.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}" if v < 1.01 else "")
    b.legend(loc="upper center", ncols=2)
    save(fig, f"search{theme}")

    fig, (a, b) = start(2, theme)
    f1 = sorted(R["category"]["per_category_f1"]["B1"].items(), key=lambda kv: kv[1])
    a.barh([k for k, _ in f1], [v for _, v in f1], color=GREEN, height=0.65)
    for k, (_, v) in enumerate(f1):
        a.text(v + 0.015, k, f"{v:.2f}", va="center", fontsize=8)
    a.set(xlim=(0, 1.05), title="F1 of each product (words, test)")
    a.tick_params(axis="y", length=0, labelsize=8)
    for (name, found), label, colour in zip(R["alerts"]["detection_rate"].items(),
                                            ["+50% in a week", "ours"], [GREY, GREEN], strict=True):
        false = R["alerts"]["false_alerts_per_week"][name]
        b.plot(list(found), list(found.values()), marker="o", color=colour,
               label=f"{label} ({false:.2f} false alerts per week)")
    b.set(ylim=(-0.03, 1.32), xlabel="size of the artificial incident", title="Incidents found")
    b.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}" if v < 1.01 else "")
    b.legend(loc="upper left", fontsize=8)
    save(fig, f"details{theme}")

    fig, (a, b) = start(2, theme)
    rules, names = ["+50% in a week", "ours"], list(R["alerts"]["detection_rate"])
    false = [R["alerts"]["false_alerts_per_week"][n] for n in names]
    drawn = a.bar(rules, false, 0.5, color=[GREY, GREEN])
    a.bar_label(drawn, [f"{v:.2f}" for v in false], padding=3)
    a.set(title="False alerts per week", ylim=(0, 11))
    for name, label, colour in zip(names, rules, [GREY, GREEN], strict=True):
        found = R["alerts"]["detection_rate"][name]
        b.plot(list(found), list(found.values()), marker="o", color=colour, label=label)
    b.set(ylim=(-0.03, 1.25), xlabel="size of the artificial incident", title="Incidents found")
    b.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}" if v < 1.01 else "")
    b.legend(loc="upper left", ncols=2)
    save(fig, f"alerts{theme}")
print("figures done")
