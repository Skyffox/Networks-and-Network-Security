"""
Networks and Network Security
Lab 5

Description: Using NetworkX we examine a dataset of a real world network
topology. In this case the infrastructure of the Indonesian island of Java. We
will find the shortest path a packet takes from a source to destination through
a number of routers. We will also analyze how a network tolerates network
failures, when a link fails between two nodes.
"""

import math
from functools import cache
from pathlib import Path

import networkx as nx
from geopy.distance import geodesic

NAME = "Jelle Ermerins"
UVANETID = "11255706"
TOPOLOGY = Path(__file__).resolve().parent / "topology.gml"


@cache
def coordinate_distance(a, b):
    """
    Returns the distance in kilometres between two (latitude, longitude)
    tuples. The results are remembered, because this calculation is slow and
    every link is used many times.
    """
    return geodesic(a, b).km


def distance(G, a, b):
    """
    Returns the distance in kilometres between two nodes of the graph,
    calculated from their latitude and longitude.
    """
    node_a = G.nodes[a]
    node_b = G.nodes[b]
    return coordinate_distance(
        (node_a["Latitude"], node_a["Longitude"]),
        (node_b["Latitude"], node_b["Longitude"]),
    )


def task1a(G, source, dest):
    """
    Calculates the shortest path between the given source and destination node
    and calculates the distance of the shortest path, with the algorithm of
    Dijkstra. We set the distance to every node, except the source, to infinity.

    Parameters
    - G: A NetworkX graph
    - source: A string, the label of a node that is part of the given graph
    - dest: A string, the label of a node that is part of the given graph

    Returns (list of nodes, integer)
    """

    # The nodes we still have to visit.
    nodes = list(G.nodes())
    dist = dict.fromkeys(nodes, math.inf)
    # The node before every node, on the shortest path from the source.
    prev = {}
    dist[source] = 0

    while nodes:
        # The path to the closest unvisited node cannot become any shorter.
        best_node = min(nodes, key=dist.get)
        nodes.remove(best_node)

        for neighbour in G.neighbors(best_node):
            # Check if the path through best_node is shorter than the known path.
            new_dist = dist[best_node] + distance(G, best_node, neighbour)
            if new_dist < dist[neighbour]:
                dist[neighbour] = new_dist
                prev[neighbour] = best_node

    if dist[dest] == math.inf:
        raise nx.NetworkXNoPath(f"No path between {source} and {dest}")

    # Walk back from the destination to the source.
    path = [dest]
    while path[-1] != source:
        path.append(prev[path[-1]])

    return path[::-1], round(dist[dest])


def task1b(G):
    """
    Returns the shortest path between Surakarta and Probolinggo.

    Parameters:
    - G: The provided topology

    Returns (list of nodes, integer)
    """

    return task1a(G, "Surakarta", "Probolinggo")


def task2a(G):
    """
    We find all shortest paths with the algorithm from task1a. Then we find the
    shortest path with the longest distance.

    Parameters:
    - G: A NetworkX graph

    Returns (list of nodes, integer)
    """

    paths = (task1a(G, i, j) for i in G.nodes() for j in G.nodes())
    return max(paths, key=lambda path: path[1])


def task2b(G):
    """
    Returns the longest shortest path with the length of that path in km.

    Parameters:
    - G: The provided topology

    Returns (list of nodes, integer)
    """

    return task2a(G)


def task3a(G, source, dest):
    """
    We make a copy of the current dataset and remove an edge from the copy.
    Then we can compare the difference in diameter between the new one and the
    original dataset by calculating the longest shortest path from task2a.

    Parameters
    - G: A NetworkX graph
    - source: A string, the label of a node that is part of the given graph
    - dest: A string, the label of a node that is part of the given graph

    Returns an integer
    """

    broken = G.copy()
    broken.remove_edge(source, dest)
    return task2a(broken)[1] - task2a(G)[1]


def task3b(G):
    """
    Returns the difference in diameter when the link between Semarang and
    Surakarta fails.

    Parameters:
    - G: The provided topology

    Returns an integer
    """

    return task3a(G, "Semarang", "Surakarta")


def task3c(G):
    """
    First we find the lowest degree in the given topology, then we find any
    nodes that correspond to this degree and add them to the dictionary.

    Parameters:
    - G: A NetworkX graph

    Returns a dictionary with integer keys and a list of nodes as value
    """

    lowest = min(degree for _, degree in G.degree())
    return {lowest: [node for node, degree in G.degree() if degree == lowest]}


def task3d(G):
    """
    Returns the name(s) of the node(s) with the lowest degree in the provided
    topology. These have the fewest links, so the fewest link failures are
    needed to disconnect them from the network.

    Parameters:
    - G: The provided topology

    Returns a dictionary with integer keys and a list of nodes as value
    """

    return task3c(G)


if __name__ == "__main__":
    # Reads the provided topology and prints the answers of each task.
    topology = nx.read_gml(TOPOLOGY)

    print("Task 1")
    route, length = task1b(topology)
    print(f"b) {route} ({length} km)")
    print()
    print("Task 2")
    route, length = task2b(topology)
    print(f"b) {route} ({length} km)")
    print()
    print("Task 3")
    print(f"b) {task3b(topology)} km")
    print(f"d) {task3d(topology)}")
