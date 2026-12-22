"""Non-vacuity check: an invariant must be able to fail.

A statement that holds in every reachable state proves nothing.
A statement that holds in no state is a modeling error. Useful
invariants have both: a reachable satisfying state (witness) and
a reachable violating state (the failure the proof rules out).

Bounded search over a declared state domain. Bounded means the
verdict is "no witness found in domain", never a proof of absence.
Expressions are evaluated with a restricted AST walker: names,
numbers, arithmetic, comparisons, and/or/not. No calls, no attrs.
"""
import ast
import itertools

OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
       ast.Mult: lambda a, b: a * b, ast.Mod: lambda a, b: a % b,
       ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b,
       ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b,
       ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b}


def _eval(node, state):
    if isinstance(node, ast.Expression):
        return _eval(node.body, state)
    if isinstance(node, ast.Constant):
        if not isinstance(node.value, (int, bool)):
            raise ValueError("only int/bool constants")
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in state:
            raise ValueError(f"unknown name {node.id}")
        return state[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.left, state),
                                   _eval(node.right, state))
    if isinstance(node, ast.Compare) and len(node.ops) == 1 \
            and type(node.ops[0]) in OPS:
        return OPS[type(node.ops[0])](_eval(node.left, state),
                                       _eval(node.comparators[0], state))
    if isinstance(node, ast.BoolOp):
        vals = [_eval(v, state) for v in node.values]
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval(node.operand, state)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand, state)
    raise ValueError(f"disallowed expression: {ast.dump(node)[:80]}")


def check_vacuity(expression, domain, reachable=None, limit=200000):
    """domain: {name: iterable of values}. reachable: optional
    predicate(state)->bool restricting to reachable states."""
    tree = ast.parse(expression, mode="eval")
    names = sorted(domain)
    witness = counterexample = None
    searched = reachable_count = 0
    for combo in itertools.product(*(list(domain[n]) for n in names)):
        searched += 1
        if searched > limit:
            break
        state = dict(zip(names, combo, strict=False))
        if reachable is not None and not reachable(state):
            continue
        reachable_count += 1
        try:
            holds = bool(_eval(tree, state))
        except ZeroDivisionError:
            continue
        if holds and witness is None:
            witness = state
        if not holds and counterexample is None:
            counterexample = state
        if witness is not None and counterexample is not None:
            break
    if witness is not None and counterexample is not None:
        verdict = "non-vacuous"
    elif witness is not None:
        verdict = "trivially-true-in-domain"
    elif counterexample is not None:
        verdict = "unsatisfiable-in-domain"
    else:
        verdict = "no-reachable-state-in-domain"
    return {"expression": expression, "verdict": verdict,
            "witness": witness, "violating_state": counterexample,
            "searched": searched, "reachable": reachable_count,
            "note": "bounded domain search; absence here is not proof"}
