"""Report plots are optional; the inference module needs only the standard library."""
from pathlib import Path


def save_plots(session, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    snapshots = list(session.snapshots.items())
    figure, axes = plt.subplots(1, len(snapshots), figsize=(5 * len(snapshots), 5), squeeze=False)
    maximum = max((value for _, posterior in snapshots for value in posterior.values()), default=1)
    for axis, (name, posterior) in zip(axes[0], snapshots):
        matrix = [[posterior.get((row, col), 0) for col in range(len(session.grid))]
                  for row in range(len(session.grid))]
        plot = axis.imshow(matrix, vmin=0, vmax=maximum, cmap="YlOrRd")
        axis.set_title(name.replace("_", "\n"), fontsize=10)
        axis.set_xlabel("Column")
        axis.set_ylabel("Row")
    figure.colorbar(plot, ax=list(axes[0]), label="P(location of a randomly chosen remaining treasure)", shrink=0.7)
    figure.suptitle(f"{session.configuration}, seed {session.seed} | Shared color scale; blocked/cleared = 0")
    figure.savefig(directory / "belief_heatmaps.png", dpi=150)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(9, 4))
    axis.plot([row["scan"] for row in session.entropy_history],
              [row["entropy"] for row in session.entropy_history], linewidth=1.5)
    axis.set(xlabel="Scan batch (0 = prior)", ylabel="Joint treasure-set entropy (bits)",
             title="Uncertainty after each scan (includes intervening exact visits)")
    axis.grid(alpha=0.2)
    figure.tight_layout()
    figure.savefig(directory / "entropy.png", dpi=150)
    plt.close(figure)
