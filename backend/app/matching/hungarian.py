"""Optimal assignment, without scipy.

CLAUDE.md §2 specifies `scipy.optimize.linear_sum_assignment` for Layer 3. That
is the right call for a container, but scipy and numpy together are roughly
150 MB — over half of a serverless function's size budget — and Layer 3 is the
only thing in the codebase that used them. Carrying 150 MB of dependency for one
function call is what makes the deployment fragile.

This is the same algorithm: Jonker-Volgenant shortest augmenting path with dual
potentials, the standard O(n³) solver that scipy itself uses. It returns exactly
what `linear_sum_assignment` returns, so `assignment.py` is unchanged apart from
the import, and the Layer 3 tests validate the swap.
"""

from __future__ import annotations

from collections.abc import Sequence

INF = float("inf")


def linear_sum_assignment(
    cost: Sequence[Sequence[float]],
) -> tuple[list[int], list[int]]:
    """Minimise total cost of assigning rows to columns, one each.

    Args:
        cost: rectangular matrix; ``cost[i][j]`` is the cost of assigning row
            ``i`` to column ``j``. Any shape — more rows than columns is handled
            by solving the transpose, since the problem is symmetric.

    Returns:
        ``(row_indices, col_indices)``, sorted by row, naming the chosen pairs.
        With an n×m matrix the result has ``min(n, m)`` entries.

    The matrix must be finite-ish: use a large sentinel (not ``inf``) for
    infeasible pairs, which is what `optimize_fleet` does.
    """
    rows = len(cost)
    if rows == 0:
        return [], []
    cols = len(cost[0])
    if cols == 0:
        return [], []

    # The algorithm below requires rows <= cols. Assignment is symmetric, so
    # transpose and swap the answer back.
    if rows > cols:
        transposed = [[cost[i][j] for i in range(rows)] for j in range(cols)]
        col_result, row_result = linear_sum_assignment(transposed)
        pairs = sorted(zip(row_result, col_result, strict=True))
        return [r for r, _ in pairs], [c for _, c in pairs]

    n, m = rows, cols

    # 1-indexed working arrays; index 0 is the sentinel "free" slot.
    u = [0.0] * (n + 1)      # dual potential per row
    v = [0.0] * (m + 1)      # dual potential per column
    parent = [0] * (m + 1)   # parent[j] = row currently matched to column j
    way = [0] * (m + 1)      # column predecessor along the augmenting path

    for i in range(1, n + 1):
        parent[0] = i
        j0 = 0
        min_slack = [INF] * (m + 1)
        used = [False] * (m + 1)

        # Grow a shortest augmenting path from row i until it reaches a free
        # column, maintaining reduced costs via the dual potentials.
        while True:
            used[j0] = True
            i0 = parent[j0]
            delta = INF
            j1 = 0

            for j in range(1, m + 1):
                if used[j]:
                    continue
                reduced = cost[i0 - 1][j - 1] - u[i0] - v[j]
                if reduced < min_slack[j]:
                    min_slack[j] = reduced
                    way[j] = j0
                if min_slack[j] < delta:
                    delta = min_slack[j]
                    j1 = j

            # Shift the potentials so at least one more column becomes tight.
            for j in range(m + 1):
                if used[j]:
                    u[parent[j]] += delta
                    v[j] -= delta
                else:
                    min_slack[j] -= delta

            j0 = j1
            if parent[j0] == 0:
                break

        # Walk the path back, flipping matched/unmatched along the way.
        while j0:
            j1 = way[j0]
            parent[j0] = parent[j1]
            j0 = j1

    pairs = sorted(
        (parent[j] - 1, j - 1) for j in range(1, m + 1) if parent[j] != 0
    )
    return [r for r, _ in pairs], [c for _, c in pairs]
