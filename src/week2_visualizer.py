"""
week2_visualizer.py
Module for generating Week 2 transit network and schedule analytics visualizations
using Matplotlib, Seaborn, and NetworkX.
"""

from pathlib import Path
from typing import Dict
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import networkx as nx

# Visual styling
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({
    "font.sans-serif": "DejaVu Sans",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 14,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 11,
    "figure.titlesize": 16,
})


def plot_headway_distribution(headways_df: pd.DataFrame, output_dir: str = "outputs/visualizations") -> str:
    """Plot distribution of bus headways (minutes) across all routes."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Clip extreme headways at 90 min for visual clarity
    clipped = headways_df["headway_min"].clip(upper=90)
    mean_val = clipped.mean()
    median_val = clipped.median()
    
    sns.histplot(clipped, bins=45, kde=True, color="#0284c7", edgecolor="#0369a1", alpha=0.6, ax=ax)
    
    ax.axvline(mean_val, color="#dc2626", linestyle="--", linewidth=2, label=f"Mean: {mean_val:.1f} min")
    ax.axvline(median_val, color="#16a34a", linestyle="-", linewidth=2, label=f"Median: {median_val:.1f} min")
    
    ax.set_xlabel("Headway (Minutes between Consecutive Buses)", fontweight="bold")
    ax.set_ylabel("Number of Departure Intervals", fontweight="bold")
    ax.set_title("Distribution of Scheduled Transit Headways (TGSRTC Network)", fontweight="bold", pad=15)
    ax.legend(frameon=True, facecolor="white", edgecolor="#cccccc")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "06_headway_distribution.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_peak_vs_offpeak_headways(headways_df: pd.DataFrame, output_dir: str = "outputs/visualizations") -> str:
    """Plot boxplot comparing service headways across Morning Peak, Evening Peak, and Off-Peak."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    df_plot = headways_df.copy()
    df_plot["headway_clipped"] = df_plot["headway_min"].clip(upper=60)
    
    palette = {"Morning Peak (08-11h)": "#f59e0b", "Evening Peak (17-20h)": "#ef4444", "Off-Peak": "#3b82f6"}
    
    sns.boxplot(
        data=df_plot, x="period", y="headway_clipped",
        palette=palette, ax=ax, width=0.45, showmeans=True,
        meanprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black", "markersize": "7"}
    )
    
    ax.set_xlabel("Operating Time Window", fontweight="bold")
    ax.set_ylabel("Scheduled Headway (Minutes, clipped at 60m)", fontweight="bold")
    ax.set_title("Transit Headway Comparison: Peak Hours vs. Off-Peak (TGSRTC)", fontweight="bold", pad=15)
    
    plt.tight_layout()
    out_path = Path(output_dir) / "07_peak_vs_offpeak_headways.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_commercial_speed_distribution(route_metrics_df: pd.DataFrame, output_dir: str = "outputs/visualizations") -> str:
    """Plot distribution of commercial operating speeds across Hyderabad routes."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    speeds = route_metrics_df["avg_commercial_speed_kmh"].dropna()
    mean_speed = speeds.mean()
    median_speed = speeds.median()
    
    sns.histplot(speeds, bins=35, kde=True, color="#8b5cf6", edgecolor="#6d28d9", alpha=0.6, ax=ax)
    
    ax.axvline(mean_speed, color="#dc2626", linestyle="--", linewidth=2, label=f"Mean: {mean_speed:.1f} km/h")
    ax.axvline(median_speed, color="#10b981", linestyle="-", linewidth=2, label=f"Median: {median_speed:.1f} km/h")
    
    ax.set_xlabel("Scheduled Commercial Speed (km/h)", fontweight="bold")
    ax.set_ylabel("Number of Routes", fontweight="bold")
    ax.set_title("Commercial Operating Speed Profile Across TGSRTC Bus Routes", fontweight="bold", pad=15)
    ax.legend(frameon=True, facecolor="white", edgecolor="#cccccc")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "08_commercial_speed_distribution.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_top_centrality_stops(centrality_df: pd.DataFrame, output_dir: str = "outputs/visualizations", top_n: int = 15) -> str:
    """Plot top N transfer hubs ranked by network degree centrality."""
    fig, ax = plt.subplots(figsize=(12, 6))
    
    top_stops = centrality_df.head(top_n).sort_values("total_degree", ascending=True)
    
    palette = sns.color_palette("mako", n_colors=top_n)
    bars = ax.barh(top_stops["stop_name"], top_stops["total_degree"], color=palette, edgecolor="#1f2937", height=0.65)
    
    ax.set_xlabel("Total Network Degree (In-Degree + Out-Degree)", fontweight="bold")
    ax.set_ylabel("Transit Stop / Transfer Node", fontweight="bold")
    ax.set_title(f"Top {top_n} Transit Hubs Ranked by Network Degree Connectivity (NetworkX)", fontweight="bold", pad=15)
    
    for bar in bars:
        width = bar.get_width()
        ax.text(width + 0.5, bar.get_y() + bar.get_height() / 2, f"{int(width)} edges",
                ha="left", va="center", fontsize=9, fontweight="bold")
        
    plt.tight_layout()
    out_path = Path(output_dir) / "09_network_degree_centrality.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_network_corridor_graph(
    G: nx.DiGraph,
    centrality_df: pd.DataFrame,
    output_dir: str = "outputs/visualizations",
    subgraph_nodes_count: int = 40
) -> str:
    """Visualize topological transit network graph for the central high-degree transfer corridor."""
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Select top N most connected transit stops
    top_nodes = centrality_df.head(subgraph_nodes_count)["stop_id"].tolist()
    subgraph = G.subgraph(top_nodes).copy()
    
    # Fallback if too few induced edges: add neighbors
    if subgraph.number_of_edges() < 20:
        expanded_nodes = set(top_nodes)
        for n in top_nodes[:15]:
            expanded_nodes.update(list(G.neighbors(n))[:3])
        subgraph = G.subgraph(list(expanded_nodes)[:subgraph_nodes_count]).copy()
        
    pos = nx.spring_layout(subgraph, k=0.45, seed=42)
    
    # Node sizes proportional to degree
    degrees = dict(subgraph.degree())
    node_sizes = [max(120, degrees[n] * 45) for n in subgraph.nodes()]
    
    # Draw edges
    nx.draw_networkx_edges(
        subgraph, pos, ax=ax,
        edge_color="#94a3b8", arrowstyle="->", arrowsize=10, width=1.2, alpha=0.6
    )
    
    # Draw nodes
    nx.draw_networkx_nodes(
        subgraph, pos, ax=ax,
        node_size=node_sizes, node_color="#3b82f6", edgecolors="#1e3a8a", linewidths=1.5
    )
    
    # Labels for top 15 highest degree nodes
    top_labels = {}
    for n in top_nodes[:12]:
        if n in subgraph:
            raw_name = G.nodes[n].get("name", n)
            # Truncate
            clean_name = raw_name[:18] if len(raw_name) > 18 else raw_name
            top_labels[n] = clean_name
            
    nx.draw_networkx_labels(
        subgraph, pos, labels=top_labels, ax=ax,
        font_size=9, font_weight="bold", font_color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#ffffff", edgecolor="#cbd5e1", alpha=0.85)
    )
    
    ax.set_title("Core Transit Network Graph Topology (High-Degree Interchange Corridors)", fontweight="bold", pad=20)
    ax.axis("off")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "10_transit_network_graph_subgraph.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def generate_week2_visualizations(
    headways_df: pd.DataFrame,
    route_metrics_df: pd.DataFrame,
    centrality_df: pd.DataFrame,
    G: nx.DiGraph,
    output_dir: str = "outputs/visualizations"
) -> Dict[str, str]:
    """Generate the full suite of Week 2 visualizations."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    generated = {}
    
    print("[VIZ] Generating 06_headway_distribution.png...")
    generated["headway_dist"] = plot_headway_distribution(headways_df, output_dir)
    
    print("[VIZ] Generating 07_peak_vs_offpeak_headways.png...")
    generated["peak_headways"] = plot_peak_vs_offpeak_headways(headways_df, output_dir)
    
    print("[VIZ] Generating 08_commercial_speed_distribution.png...")
    generated["commercial_speed"] = plot_commercial_speed_distribution(route_metrics_df, output_dir)
    
    print("[VIZ] Generating 09_network_degree_centrality.png...")
    generated["degree_centrality"] = plot_top_centrality_stops(centrality_df, output_dir)
    
    print("[VIZ] Generating 10_transit_network_graph_subgraph.png...")
    generated["network_graph"] = plot_network_corridor_graph(G, centrality_df, output_dir)
    
    print(f"[VIZ] Week 2 charts generated in {output_dir}/")
    return generated
