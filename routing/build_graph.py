"""
Build Bangalore road network graph using OSMnx
Downloads from OpenStreetMap and saves as GraphML
"""
import osmnx as ox
import os
from pathlib import Path

def build_bangalore_graph():
    """
    Download Bangalore road network from OSM
    Network type: 'drive' (for motorized vehicles)
    """
    print("=" * 60)
    print("Building Bangalore Road Network Graph")
    print("=" * 60)
    
    print("\n1. Downloading Bangalore road network from OpenStreetMap...")
    print("   (Using central area for faster download)")
    
    try:
        # Download drive network for central Bangalore area (faster than full city)
        # Center: Vidhana Soudha, covers our main monitored segments
        G = ox.graph_from_point(
            (12.9716, 77.5946),  # Bangalore center coordinates
            dist=8000,  # 8km radius from center
            network_type="drive",
            simplify=True
        )
        
        print(f"   ✓ Downloaded graph with {len(G.nodes)} nodes and {len(G.edges)} edges")
        
        # Add travel time as edge attribute
        print("\n2. Computing base travel times...")
        G = ox.add_edge_speeds(G)
        G = ox.add_edge_travel_times(G)
        print("   ✓ Added speed and travel time attributes")
        
        # Save to file
        output_path = Path(__file__).parent / "bangalore.graphml"
        print(f"\n3. Saving graph to {output_path}...")
        ox.save_graphml(G, filepath=output_path)
        print("   ✓ Graph saved successfully")
        
        # Print statistics
        print("\n" + "=" * 60)
        print("Graph Statistics:")
        print("=" * 60)
        print(f"Nodes: {len(G.nodes):,}")
        print(f"Edges: {len(G.edges):,}")
        print(f"Average degree: {sum(dict(G.degree()).values()) / len(G.nodes):.2f}")
        print(f"Network type: drive")
        print(f"File size: {os.path.getsize(output_path) / (1024*1024):.2f} MB")
        print("=" * 60)
        
        return G
        
    except Exception as e:
        print(f"\n❌ Error building graph: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    # Ensure output directory exists
    output_dir = Path(__file__).parent
    output_dir.mkdir(exist_ok=True)
    
    # Check if graph already exists
    graph_path = output_dir / "bangalore.graphml"
    
    if graph_path.exists():
        print(f"Graph already exists at {graph_path}")
        print("To rebuild, delete the file and run again.")
        
        response = input("\nRebuild graph? (y/n): ").strip().lower()
        if response != 'y':
            print("Skipping rebuild")
            return
    
    # Build graph
    G = build_bangalore_graph()
    
    if G:
        print("\n✓ Bangalore road graph ready for routing!")
        print(f"   Location: {graph_path}")
    else:
        print("\n❌ Failed to build graph")

if __name__ == "__main__":
    main()
