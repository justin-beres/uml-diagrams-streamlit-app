from __future__ import annotations

from collections.abc import Callable, Mapping, MutableMapping

import pandas as pd


TableCollection = Mapping[str, pd.DataFrame]
SessionState = MutableMapping[str, object]


def copy_table_collection(tables: TableCollection) -> dict[str, pd.DataFrame]:
    """Copy table dataframes so drafts and preview snapshots do not alias."""
    return {name: frame.copy(deep=True) for name, frame in tables.items()}


def table_collections_equal(
    left: TableCollection,
    right: TableCollection,
) -> bool:
    return left.keys() == right.keys() and all(
        left[name].equals(right[name]) for name in left
    )


def initialize_table_drafts(
    session_state: SessionState,
    key: str,
    source_factory: Callable[[], TableCollection],
) -> dict[str, pd.DataFrame]:
    """Initialize a session draft once, retaining it across later page runs."""
    if key not in session_state:
        session_state[key] = copy_table_collection(source_factory())
    return session_state[key]  # type: ignore[return-value]


def get_table_drafts(
    session_state: SessionState,
    key: str,
) -> dict[str, pd.DataFrame]:
    return session_state.get(key, {})  # type: ignore[return-value]


def store_table_drafts(
    session_state: SessionState,
    key: str,
    tables: TableCollection,
) -> dict[str, pd.DataFrame]:
    copied = copy_table_collection(tables)
    session_state[key] = copied
    return copied
