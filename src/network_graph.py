"""
network_graph.py
Module for constructing and analyzing the transit network topology using NetworkX.
Computes graph topological properties, node degree metrics, betweenness centrality,
and PageRank to identify key transit transfer hubs and bottlenecks.
"""

from typing import Dict, Any, Tuple
import networkx as nx
import pandas as pd
import numpy as np


def construct_transit_graph(
    stops_df: pd.DataFrame,
    enriched_stop_times_df: pd.DataFrame,
    trips_df: pd.DataFrame
) -> Tuple[nx.DiGraph, pd.DataFrame]:
    """Build a directed transit network graph where nodes are stops and edges are consecutive transit legs.
    
    Args:
        stops_df: Stops DataFrame.
        enriched_stop_times_df: Stop times DataFrame containing segment_dist_km and segment_time_min.
        trips_df: Trips DataFrame with route_id.
        
    Returns:
        Tuple of (NetworkX DiGraph, edge_summary_df).
    """
    print("[GRAPH] Initializing directed graph G(V, E)...")
    G = nx.DiGraph()
    
    # 1. Add all stops as nodes with geographic attributes
    print(f"[GRAPH] Adding {len(stops_df):,} stops as nodes...")
    for _, row in stops_df.iterrows():
        G.add_node(
            str(row["stop_id"]),
            name=str(row["stop_name"]),
            lat=float(row["stop_lat"]) if pd.notna(row["stop_lat"]) else 0.0,
            lon=float(row["stop_lon"]) if pd.notna(row["stop_lon"]) else 0.0,
            zone=str(row.get("zone_id", ""))
        )
        
    # 2. Extract consecutive stop pairs (u -> v)
    st = enriched_stop_times_df.copy()
    st["next_stop_id"] = st["stop_id"].shift(-1)
    st["next_trip_id"] = st["trip_id"].shift(-1)
    
    # Valid segments must belong to the exact same trip
    valid_segments = st[st["trip_id"] == st["next_trip_id"]].copy()
    
    # Merge route_id from trips
    valid_segments = valid_segments.merge(trips_df[["trip_id", "route_id"]], on="trip_id", how="left")
    
    print(f"[GRAPH] Processing {len(valid_segments):,} directed transit segments...")
    # Aggregate edge attributes
    edge_agg = valid_segments.groupby(["stop_id", "next_stop_id"]).agg(
        trip_frequency=("trip_id", "count"),
        unique_routes=("route_id", "nunique"),
        avg_travel_time_min=("segment_time_min", "mean"),
        distance_km=("segment_dist_km", "first")
    ).reset_index()
    
    edge_agg.rename(columns={"stop_id": "u", "next_stop_id": "v"}, inplace=True)
    
    # Add directed edges to NetworkX graph
    for _, row in edge_agg.iterrows():
        u = str(row["u"])
        v = str(row["v"])
        if G.has_node(u) and G.has_node(v):
            G.add_edge(
                u, v,
                weight=round(float(row["avg_travel_time_min"]), 2),
                distance_km=round(float(row["distance_km"]), 3),
                frequency=int(row["trip_frequency"]),
                unique_routes=int(row["unique_routes"])
            )
            
    print(f"[GRAPH] Graph constructed: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} directed edges.")
    return G, edge_agg


def compute_network_topology_metrics(G: nx.DiGraph) -> Dict[str, Any]:
    """Compute high-level topological properties of the transit network graph."""
    num_nodes = G.number_of_nodes()
    num_edges = G.number_of_edges()
    density = nx.density(G)
    
    # Connected components
    wcc = list(nx.weakly_connected_components(G))
    scc = list(nx.strongly_connected_components(G))
    largest_wcc_size = len(max(wcc, key=len)) if wcc else 0
    largest_scc_size = len(max(scc, key=len)) if scc else 0
    
    in_degrees = [d for n, d in G.in_degree()]
    out_degrees = [d for n, d in G.out_degree()]
    
    return {
        "num_nodes": num_nodes,
        "num_edges": num_edges,
        "density": round(float(density), 6),
        "weakly_connected_components": len(wcc),
        "largest_wcc_size": largest_wcc_size,
        "largest_wcc_coverage_pct": round(largest_wcc_size / num_nodes * 100, 2),
        "strongly_connected_components": len(scc),
        "largest_scc_size": largest_scc_size,
        "largest_scc_coverage_pct": round(largest_scc_size / num_nodes * 100, 2),
        "avg_in_degree": round(float(np.mean(in_degrees)), 2),
        "max_in_degree": int(np.max(in_degrees)),
        "avg_out_degree": round(float(np.mean(out_degrees)), 2),
        "max_out_degree": int(np.max(out_degrees))
    }


def compute_stop_centrality_metrics(
    G: nx.DiGraph,
    stops_df: pd.DataFrame,
    stop_times_df: pd.DataFrame,
    trips_df: pd.DataFrame,
    betweenness_samples: int = 150
) -> pd.DataFrame:
    """Compute Degree Centrality, PageRank, and Betweenness Centrality across transit stops.
    
    Args:
        G: NetworkX directed graph.
        stops_df: Raw stops DataFrame.
        stop_times_df: Raw stop_times DataFrame.
        trips_df: Raw trips DataFrame.
        betweenness_samples: Number of sample nodes for fast betweenness approximation.
        
    Returns:
        DataFrame with node centrality rankings.
    """
    print("[CENTRALITY] Calculating Degree Centrality...")
    deg_centrality = nx.degree_centrality(G)
    in_deg_centrality = nx.in_degree_centrality(G)
    out_deg_centrality = nx.out_degree_centrality(G)
    
    print("[CENTRALITY] Calculating PageRank...")
    pagerank = nx.pagerank(G, alpha=0.85, max_iter=100)
    
    print(f"[CENTRALITY] Calculating Betweenness Centrality (approximated with k={betweenness_samples} samples)...")
    betweenness = nx.betweenness_centrality(G, k=betweenness_samples, normalized=True, weight="weight", seed=42)
    
    # Calculate stop visit counts and distinct routes serving each stop
    st_merged = stop_times_df.merge(trips_df[["trip_id", "route_id"]], on="trip_id", how="left")
    stop_activity = st_merged.groupby("stop_id").agg(
        total_trip_visits=("trip_id", "count"),
        distinct_routes=("route_id", "nunique")
    ).reset_index()
    
    records = []
    for node_id, data in G.nodes(data=True):
        records.append({
            "stop_id": node_id,
            "stop_name": data.get("name", ""),
            "stop_lat": data.get("lat", 0.0),
            "stop_lon": data.get("lon", 0.0),
            "in_degree": G.in_degree(node_id),
            "out_degree": G.out_degree(node_id),
            "total_degree": G.degree(node_id),
            "degree_centrality": round(deg_centrality.get(node_id, 0.0), 5),
            "in_degree_centrality": round(in_deg_centrality.get(node_id, 0.0), 5),
            "out_degree_centrality": round(out_deg_centrality.get(node_id, 0.0), 5),
            "betweenness_centrality": round(betweenness.get(node_id, 0.0), 5),
            "pagerank": round(pagerank.get(node_id, 0.0), 6)
        })
        
    centrality_df = pd.DataFrame(records)
    centrality_df = centrality_df.merge(stop_activity, on="stop_id", how="left")
    centrality_df["total_trip_visits"] = centrality_df["total_trip_visits"].fillna(0).astype(int)
    centrality_df["distinct_routes"] = centrality_df["distinct_routes"].fillna(0).astype(int)
    
    # Sort by degree centrality descending
    centrality_df = centrality_df.sort_values(by="total_degree", ascending=False)
    return centrality_df
