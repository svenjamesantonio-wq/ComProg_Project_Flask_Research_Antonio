from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "outputs" / "tables" / "aqu01_filtered_data.csv"
STATIC_DIR = BASE_DIR / "outputs" / "static"
ANIM_DIR = BASE_DIR / "outputs" / "animations"


def build_static_graphs(df: pd.DataFrame) -> None:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["figure.dpi"] = 150

    # 1. Dissolved Oxygen (DO) over time with 5.0 mg/L reference line
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(df["timestamp"], df["DO"], linewidth=0.8, color="#1f77b4", label="DO (mg/L)")
    ax.axhline(5.0, color="#d62728", linestyle="--", linewidth=1.2, label="5.0 mg/L Low-DO Threshold")
    ax.set_title("AQU-01 (Station3): Dissolved Oxygen Time Series")
    ax.set_xlabel("Timestamp")
    ax.set_ylabel("Dissolved Oxygen (DO)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(STATIC_DIR / "aqu01_do_timeseries.png")
    plt.close(fig)

    # 2. DO distribution across label groups
    fig, ax = plt.subplots(figsize=(7, 4.5))
    groups = sorted(df["label"].dropna().unique())
    data_by_group = [df.loc[df["label"] == g, "DO"].dropna() for g in groups]
    ax.boxplot(data_by_group, tick_labels=[f"Label {int(g)}" for g in groups], patch_artist=True)
    ax.set_title("AQU-01 (Station3): DO Distribution by Label Group")
    ax.set_xlabel("Label Group")
    ax.set_ylabel("Dissolved Oxygen (DO)")
    fig.tight_layout()
    fig.savefig(STATIC_DIR / "aqu01_do_by_label.png")
    plt.close(fig)

    # 3. Temperature vs. DO scatter plot
    fig, ax = plt.subplots(figsize=(7, 4.5))
    scatter = ax.scatter(df["TEMP"], df["DO"], c=df["label"], cmap="coolwarm", alpha=0.5, s=10)
    ax.set_title("AQU-01 (Station3): Temperature vs. Dissolved Oxygen")
    ax.set_xlabel("Temperature (TEMP)")
    ax.set_ylabel("Dissolved Oxygen (DO)")
    cbar = fig.colorbar(scatter, ax=ax)
    cbar.set_label("Label")
    fig.tight_layout()
    fig.savefig(STATIC_DIR / "aqu01_temp_vs_do.png")
    plt.close(fig)


def build_animations(df: pd.DataFrame) -> None:
    ANIM_DIR.mkdir(parents=True, exist_ok=True)
    step = max(1, len(df) // 120)
    sampled = df.iloc[::step].reset_index(drop=True)

    # 1. Playable DO time-series progression
    frames_do = []
    for i in range(1, len(sampled) + 1):
        sub = sampled.iloc[:i]
        frames_do.append(
            go.Frame(
                name=str(i),
                data=[go.Scatter(x=sub["timestamp"], y=sub["DO"], mode="lines+markers")],
            )
        )

    fig1 = go.Figure(
        data=[
            go.Scatter(
                x=sampled["timestamp"].iloc[:1],
                y=sampled["DO"].iloc[:1],
                mode="lines+markers",
                name="DO",
            )
        ],
        layout=go.Layout(
            title="AQU-01 (Station3): Animated DO Progression",
            xaxis=dict(title="Timestamp", range=[sampled["timestamp"].min(), sampled["timestamp"].max()]),
            yaxis=dict(title="DO", range=[float(sampled["DO"].min()) - 0.5, float(sampled["DO"].max()) + 0.5]),
            updatemenus=[
                dict(
                    type="buttons",
                    showactive=False,
                    buttons=[
                        dict(label="Play", method="animate", args=[None, dict(frame=dict(duration=80, redraw=True), fromcurrent=True)]),
                        dict(label="Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
                    ],
                )
            ],
        ),
        frames=frames_do,
    )
    fig1.write_html(str(ANIM_DIR / "aqu01_anim_do.html"), include_plotlyjs="cdn")

    # 2. Playable Temperature vs. DO scatter progression
    frames_scatter = []
    for i in range(1, len(sampled) + 1):
        sub = sampled.iloc[:i]
        frames_scatter.append(
            go.Frame(
                name=str(i),
                data=[go.Scatter(x=sub["TEMP"], y=sub["DO"], mode="markers")],
            )
        )

    fig2 = go.Figure(
        data=[
            go.Scatter(
                x=sampled["TEMP"].iloc[:1],
                y=sampled["DO"].iloc[:1],
                mode="markers",
                name="TEMP vs DO",
            )
        ],
        layout=go.Layout(
            title="AQU-01 (Station3): Animated Temperature vs. DO",
            xaxis=dict(title="TEMP", range=[float(sampled["TEMP"].min()) - 0.5, float(sampled["TEMP"].max()) + 0.5]),
            yaxis=dict(title="DO", range=[float(sampled["DO"].min()) - 0.5, float(sampled["DO"].max()) + 0.5]),
            updatemenus=[
                dict(
                    type="buttons",
                    showactive=False,
                    buttons=[
                        dict(label="Play", method="animate", args=[None, dict(frame=dict(duration=80, redraw=True), fromcurrent=True)]),
                        dict(label="Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
                    ],
                )
            ],
        ),
        frames=frames_scatter,
    )
    fig2.write_html(str(ANIM_DIR / "aqu01_anim_temp_do.html"), include_plotlyjs="cdn")


if __name__ == "__main__":
    data = pd.read_csv(DATA_FILE)
    data["timestamp"] = pd.to_datetime(data["timestamp"])
    build_static_graphs(data)
    build_animations(data)
    print("Generated 3 PNG graphs in outputs/static and 2 HTML animations in outputs/animations.")
