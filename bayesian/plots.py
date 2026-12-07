"""Report plots are optional; the inference module needs only the standard library."""
from pathlib import Path


TITLES = {"initial": "Prior (t=0)", "after_10_scans": "After 10 scans",
          "first_detection_before_confirmation": "At first detection"}


def treasure_markers(session, snapshot):
    """True treasure cells at a snapshot, split into (still hidden, already collected)."""
    visited = set(session.path[:session.snapshot_moves[snapshot] + 1])
    treasures = session.environment.treasure_positions
    return sorted(treasures - visited), sorted(treasures & visited)


def save_plots(session, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    # oldest first: a treasure can be found before the tenth scan
    snapshots = sorted(session.snapshots.items(), key=lambda item: session.snapshot_moves[item[0]])
    figure, axes = plt.subplots(1, len(snapshots), figsize=(5 * len(snapshots), 5), squeeze=False,
                                layout="constrained")
    maximum = max((value for _, posterior in snapshots for value in posterior.values()), default=1)
    for axis, (name, posterior) in zip(axes[0], snapshots):
        matrix = [[posterior.get((row, col), 0) for col in range(len(session.grid))]
                  for row in range(len(session.grid))]
        plot = axis.imshow(matrix, vmin=0, vmax=maximum, cmap="YlOrRd")
        hidden, collected = treasure_markers(session, name)
        for cells, label, style in (
                (hidden, "true treasure (unknown to agent)", dict(marker="*", s=130, facecolors="none")),
                (collected, "already collected", dict(marker="P", s=90, facecolors="black"))):
            axis.scatter([col for _, col in cells], [row for row, _ in cells],
                         edgecolors="blue", label=label if cells else None, **style)
        axis.set_title(TITLES[name], fontsize=11)
        axis.set_xlabel("Column")
        axis.set_ylabel("Row")
    figure.colorbar(plot, ax=list(axes[0]), label="Belief b(i, j), sums to 1", shrink=0.7)
    # one legend entry per label, even though every panel draws it
    handles = {label: handle for axis in axes[0] for handle, label in zip(*axis.get_legend_handles_labels())}
    figure.legend(handles.values(), handles.keys(), loc="outside lower center", ncols=2)
    figure.suptitle(f"{session.configuration}, seed {session.seed} | Shared color scale; blocked/cleared = 0")
    figure.savefig(directory / "belief_heatmaps.png", dpi=150)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(9, 4))
    axis.plot([row["scan"] for row in session.entropy_history],
              [row["entropy"] for row in session.entropy_history], linewidth=1.5)
    pickups, moves = [], 0
    for event in session.events:
        if event["action"] == "move":
            moves += 1
            if event["treasure"]:
                # the first point logged at this move number is the one right after the pickup
                pickups.append(next(row for row in session.entropy_history if row["moves"] == moves))
    if pickups:
        axis.scatter([row["scan"] for row in pickups], [row["entropy"] for row in pickups],
                     color="crimson", zorder=3, label="treasure collected")
        axis.legend()
    axis.set(xlabel="Scan (0 = prior)", ylabel="Belief entropy (nats)",
             title="Belief entropy after each scan and each pickup")
    axis.grid(alpha=0.2)
    figure.tight_layout()
    figure.savefig(directory / "entropy.png", dpi=150)
    plt.close(figure)
