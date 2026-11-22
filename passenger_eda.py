
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# Load passenger and overcrowding data
df = pd.read_csv(
    DATA_DIR / "overcrowding_analysis.csv",
    dtype={"route_id": str}
)

print("Generating passenger EDA graphs...")

# 1. Hourly Ridership Curve
hourly = df.groupby("hour")[
    "estimated_hourly_passengers"
].sum().sort_index()

plt.figure(figsize=(12, 6))
plt.plot(hourly.index, hourly.values,
         marker="o", color="blue")

plt.title("Estimated Hourly Ridership")
plt.xlabel("Service Hour")
plt.ylabel("Estimated Passenger Journeys")
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(
    REPORT_DIR / "hourly_ridership_curve.png",
    dpi=150
)
plt.close()


# 2. Overcrowding Distribution
status = df["overcrowding_status"].value_counts()

status = status.reindex(
    ["Balanced", "Overcrowded"],
    fill_value=0
)

plt.figure(figsize=(8, 6))
plt.bar(
    status.index,
    status.values,
    color=["green", "red"]
)

for i, value in enumerate(status.values):
    plt.text(i, value, str(value), ha="center", va="bottom")

plt.title("Simulated Overcrowding Distribution")
plt.xlabel("Classification")
plt.ylabel("Route-Hour Records")
plt.tight_layout()
plt.savefig(
    REPORT_DIR / "overcrowding_distribution.png",
    dpi=150
)
plt.close()


# 3. Top 10 Overcrowding Routes
top_routes = df.groupby("route_id")[
    "occupancy_proxy_percent"
].max().nlargest(10)

plt.figure(figsize=(12, 6))
plt.barh(
    top_routes.index,
    top_routes.values,
    color="tomato"
)

plt.gca().invert_yaxis()
plt.axvline(
    100,
    color="black",
    linestyle="--",
    label="Simulated Capacity Threshold"
)

plt.title("Top 10 Routes by Peak Simulated Passenger Pressure")
plt.xlabel("Maximum Occupancy Proxy (%)")
plt.ylabel("Route ID")
plt.legend()
plt.tight_layout()
plt.savefig(
    REPORT_DIR / "top_overcrowded_routes.png",
    dpi=150
)
plt.close()


# 4. Overcrowding Heatmap
selected = df[
    df["route_id"].isin(top_routes.index)
]

heatmap = selected.pivot_table(
    index="route_id",
    columns="hour",
    values="occupancy_proxy_percent",
    aggfunc="mean"
)

heatmap = heatmap.reindex(
    index=top_routes.index,
    columns=range(
        int(df["hour"].min()),
        int(df["hour"].max()) + 1
    )
)

cmap = plt.get_cmap("YlOrRd").copy()
cmap.set_bad("lightgray")

plt.figure(figsize=(14, 6))
plt.imshow(
    heatmap.values,
    aspect="auto",
    cmap=cmap
)

plt.colorbar(label="Simulated Occupancy Proxy (%)")
plt.xticks(
    range(len(heatmap.columns)),
    heatmap.columns
)
plt.yticks(
    range(len(heatmap.index)),
    heatmap.index
)

plt.title("Simulated Route-Hour Overcrowding Heatmap")
plt.xlabel("Service Hour")
plt.ylabel("Route ID")
plt.tight_layout()
plt.savefig(
    REPORT_DIR / "overcrowding_heatmap.png",
    dpi=150
)
plt.close()


# Display summary
print("\nPassenger EDA completed successfully!")

print("\nTotal records:", len(df))
print("Estimated peak service hour:", hourly.idxmax())

print("\nOvercrowding summary:")
print(status)

print("\nGenerated graphs:")
print("1. hourly_ridership_curve.png")
print("2. overcrowding_distribution.png")
print("3. top_overcrowded_routes.png")
print("4. overcrowding_heatmap.png")
