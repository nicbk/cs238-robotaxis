"""Batched FIFO ranking and capacity allocation within groups.

These replace per-queue Python loops: every queue, or every segment's
inflow, is handled in one sorted pass.
"""

from __future__ import annotations

import torch
from jaxtyping import Int
from torch import Tensor


def rank_within_groups(
    group: Int[Tensor, " n"], order: Int[Tensor, " n"]
) -> Int[Tensor, " n"]:
    """0-based rank of each item by `order` among items of the same `group`.

    Example: groups [5, 5, 2, 5] with orders [30, 10, 7, 20] give ranks
    [2, 0, 0, 1]. Orders are assumed distinct within a group.
    """
    if group.numel() == 0:
        return group.clone()
    by_order = torch.argsort(order, stable=True)
    by_group = torch.argsort(group[by_order], stable=True)
    permutation = by_order[by_group]
    sorted_group = group[permutation]
    first = torch.searchsorted(sorted_group, sorted_group, side="left")
    rank_sorted = torch.arange(len(group)) - first
    rank = torch.empty_like(rank_sorted)
    rank[permutation] = rank_sorted
    return rank


def allocate_in_priority_order(
    group: Int[Tensor, " n"],
    priority: Int[Tensor, " n"],
    demand: Int[Tensor, " n"],
    capacity: Int[Tensor, " groups"],
) -> Int[Tensor, " n"]:
    """Grant each item's demand from its group's capacity, lowest priority first.

    Within a group, items are served in ascending `priority` until the
    capacity runs out; the item that crosses the limit gets the remainder.
    Example: one group of capacity 3, priorities [1, 0, 2], demands [2, 2, 2]
    gives grants [1, 2, 0].
    """
    if group.numel() == 0:
        return demand.clone()
    by_priority = torch.argsort(priority, stable=True)
    by_group = torch.argsort(group[by_priority], stable=True)
    permutation = by_priority[by_group]
    g = group[permutation]
    d = demand[permutation]
    cumulative = torch.cumsum(d, dim=0)
    first = torch.searchsorted(g, g, side="left")
    before_group = torch.where(
        first > 0, cumulative[first - 1], torch.zeros_like(first)
    )
    used_before = cumulative - d - before_group
    granted_sorted = torch.clamp(capacity[g] - used_before, min=0)
    granted_sorted = torch.minimum(granted_sorted, d)
    granted = torch.empty_like(granted_sorted)
    granted[permutation] = granted_sorted
    return granted
