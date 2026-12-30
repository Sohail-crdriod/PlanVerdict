"""JSON renderer."""

from __future__ import annotations

from planverdict.models import Review


def render_json(review: Review, *, indent: int = 2) -> str:
    return review.model_dump_json(indent=indent)
