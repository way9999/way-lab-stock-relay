"""Ship integer units at minimum cost among plans with the least shortage."""
import argparse
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def count(value, minimum=0):
    return type(value) is int and value >= minimum


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def allocate(supply, demand, routes):
    # Distinct node spaces allow the same label on both sides.
    source, sink = 0, 1
    origins = {k: i for i, k in enumerate(supply, 2)}
    destinations = {k: i for i, k in enumerate(demand, 2 + len(supply))}
    size = 2 + len(origins) + len(destinations)
    edges = []

    def connect(u, v, capacity, price):
        edges.extend(([u, v, capacity, price], [v, u, 0, -price]))
        return len(edges) - 1

    for k in supply:
        connect(source, origins[k], supply[k], 0)
    for k in demand:
        connect(destinations[k], sink, demand[k], 0)
    reverse = [connect(origins[a], destinations[b], cap, cost) for a, b, cap, cost in routes]
    while True:
        distance, parent = [None] * size, [None] * size
        distance[source] = 0
        # Reverse arcs have negative cost and can free a scarce route.
        for _ in range(size - 1):
            improved = False
            for i, (u, v, room, cost) in enumerate(edges):
                if not room or distance[u] is None:
                    continue
                value = distance[u] + cost
                if distance[v] is None or value < distance[v]:
                    distance[v], parent[v], improved = value, i, True
            if not improved:
                break
        if parent[sink] is None:
            return [edges[i][2] for i in reverse]
        path, node = [], sink
        while node != source:
            arc = parent[node]
            path.append(arc)
            node = edges[arc][0]
        amount = min(edges[i][2] for i in path)
        for i in path:
            edges[i][2] -= amount
            edges[i ^ 1][2] += amount


def solve(data):
    supply, demand, routes = data['supply'], data['demand'], data['routes']
    for table in (supply, demand):
        require(isinstance(table, dict) and all(identifier(k) and count(v) for k, v in table.items()), 'bad quantities')
    require(isinstance(routes, list), 'expected routes array')
    pairs = set()
    for route in routes:
        require(isinstance(route, list) and len(route) == 4, 'bad route')
        a, b, cap, cost = route
        require(a in supply and b in demand and count(cap) and count(cost) and (a, b) not in pairs, 'invalid or duplicate lane')
        pairs.add((a, b))
    lanes = sorted(routes, key=lambda r: (r[3], r[0], r[1]))

    def plan(quantities):
        left, short, shipments, total = supply.copy(), demand.copy(), [], 0
        for i, (a, b, cap, price) in enumerate(lanes):
            amount = min(left[a], short[b], cap) if quantities is None else quantities[i]
            if amount:
                shipments.append([a, b, amount])
                left[a] -= amount
                short[b] -= amount
                total += amount * price
        return dict(shipments=shipments, remaining=left, shortages=short, objective=[sum(short.values()), total])

    return dict(baseline=plan(None), candidate=plan(allocate(supply, demand, lanes)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='UTF-8 JSON file')
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding='utf-8-sig'))
        require(isinstance(data, dict), 'expected an input object')
        result = solve(data)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(f'invalid input: {exc}')
    print(json.dumps(result, indent=2))
