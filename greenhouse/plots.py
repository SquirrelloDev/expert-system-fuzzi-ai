"""Wykresy funkcji przynależności i wyniku wnioskowania (wymaga matplotlib)."""

from __future__ import annotations

from pathlib import Path

from .system import GreenhouseExpertSystem, Recommendation


def plot_membership_functions(system: GreenhouseExpertSystem, path: str | Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    variables = list(system.fuzzy.variables.values())
    fig, axes = plt.subplots(len(variables), 1, figsize=(8, 2.2 * len(variables)))
    for ax, var in zip(axes, variables):
        x = var.grid()
        for term, mf in var.sets.items():
            ax.plot(x, mf(x), label=term, linewidth=2)
        ax.set_title(f"{var.label} [{var.unit}]")
        ax.set_ylim(-0.05, 1.05)
        ax.set_ylabel("μ")
        ax.legend(loc="center right", fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle(f"Funkcje przynależności – uprawa: {system.profile.name}")
    fig.tight_layout()
    path = Path(path)
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def plot_inference(system: GreenhouseExpertSystem, rec: Recommendation, path: str | Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    outputs = system.fuzzy.outputs
    crisp = {"N": rec.irrigation, "W": rec.ventilation, "O": rec.heating}
    fig, axes = plt.subplots(len(outputs), 1, figsize=(8, 2.4 * len(outputs)))
    for ax, (name, var) in zip(axes, outputs.items()):
        x = var.grid()
        for term, mf in var.sets.items():
            ax.plot(x, mf(x), "--", linewidth=1, label=term)
        ax.fill_between(x, rec.fuzzy.aggregated[name], alpha=0.4, color="tab:green", label="agregacja")
        ax.axvline(crisp[name], color="black", linewidth=2, label=f"wynik = {crisp[name]:.1f}")
        ax.set_title(f"{var.label} [{var.unit}]")
        ax.set_ylim(-0.05, 1.05)
        ax.legend(loc="center right", fontsize=8)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    path = Path(path)
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path
