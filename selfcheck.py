"""Replay a greedy decision and compare the alternative to exhaustive search."""
import json
from pathlib import Path
from random import Random
from itertools import product


def sample(r):
    supply = {k: r.randrange(5) for k in 'AB'}
    demand = {k: r.randrange(5) for k in 'ABC'}
    return dict(supply=supply, demand=demand, routes=[
        [a, b, r.randrange(3), r.randrange(8)] for a in supply for b in demand if r.randrange(4)])


def audit(d, plan, greedy):
    shipments = {}
    for a, b, qty in plan['shipments']:
        check((a, b) not in shipments and type(qty) is int and qty > 0, 'duplicate lane or invalid shipment')
        shipments[a, b] = qty
    left, missing, cost = d['supply'].copy(), d['demand'].copy(), 0
    for a, b, cap, price in sorted(d['routes'], key=lambda t: (t[3], t[0], t[1])):
        qty = shipments.pop((a, b), 0)
        limit = min(left[a], missing[b], cap)
        check(qty <= limit and (not greedy or qty == limit), 'capacity, stock or greedy order')
        left[a] -= qty
        missing[b] -= qty
        cost += price * qty
    check(not shipments and plan['remaining'] == left and plan['shortages'] == missing, 'shipment balance')
    return [sum(missing.values()), cost]


def oracle(d):
    routes = d['routes']
    scores = []
    for q in product(*(range(lane[2]+1) for lane in routes)):
        if all(sum(units for units, lane in zip(q, routes) if lane[side] == k) <= capacity
               for side, key in enumerate(('supply', 'demand')) for k, capacity in d[key].items()):
            scores.append([sum(d['demand'].values()) - sum(q), sum(x * y[3] for x, y in zip(q, routes))])
    return min(scores)


def invalid(d):
    return dict(d, routes=d['routes'] * 2)

from project import solve


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def evaluate(data):
    before = json.dumps(data, sort_keys=True)
    result = solve(data)
    check(json.dumps(data, sort_keys=True) == before, 'input was modified')
    best = oracle(data)
    for arm in ('baseline', 'candidate'):
        plan = result[arm]
        check((plan is None) == (best is None), 'wrong feasibility')
        if plan is not None:
            actual = audit(data, plan, arm == 'baseline')
            check(all(type(x) is int for x in plan['objective']) and actual == plan['objective'], 'wrong score')
            if arm == 'candidate':
                check(actual == best, f'{actual} differs from exhaustive {best} for {data}')
    return result, best


def main():
    example = json.loads(Path(__file__).with_name('example.json').read_text('utf-8'))
    result, best = evaluate(example)
    check(best < result['baseline']['objective'], 'example should change the decision')
    control = dict(supply={'x':1}, demand={'x':2}, routes=[['x','x',2,3]])
    result, best = evaluate(control)
    check(result['baseline']['objective'] == best, 'tie control')
    try:
        solve(invalid(example))
    except ValueError:
        pass
    else:
        raise AssertionError('malformed record accepted')
    rng = Random(613206)
    for _ in range(80):
        evaluate(sample(rng))
    print('OK: example, control, invalid input, 80 exhaustive comparisons')


if __name__ == '__main__':
    main()
