"""A message for the user, shown as a toast; with an action it waits until the user reacts."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Notice:
    text: str
    action: str | None = None
    on_action: Callable[[], None] | None = None
