"""Pattern library page: browse and search the P01-P12 failure patterns."""

from __future__ import annotations

from typing import Any

import streamlit as st

from app import patterns
from .common import esc, render_empty_card, render_page_head


def _matches(pattern: dict[str, Any], query: str) -> bool:
    terms = [term for term in str(query or "").lower().split() if term]
    if not terms:
        return True
    haystack = " ".join(
        [
            pattern["id"],
            pattern["name"],
            pattern["summary"],
            *pattern.get("symptoms", []),
            *pattern.get("causes", []),
            *pattern.get("fixes", []),
            *pattern.get("checks", []),
            *pattern.get("keywords", []),
        ]
    ).lower()
    return all(term in haystack for term in terms)


def _list_html(items: list[str]) -> str:
    items = [str(item).strip() for item in (items or []) if str(item).strip()]
    if not items:
        return '<p class="info-text muted-text">Not provided</p>'
    return '<ul class="info-list">' + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def _pattern_lists_html(pattern: dict[str, Any]) -> str:
    def card(title: str, items: list[str]) -> str:
        return f'<div class="card"><h4>{esc(title)}</h4>{_list_html(items)}</div>'

    keywords = ", ".join(pattern.get("keywords") or [])
    return (
        card("Symptoms", pattern.get("symptoms") or [])
        + card("Likely causes", pattern.get("causes") or [])
        + card("Structural fixes", pattern.get("fixes") or [])
        + card("Diagnostic checks", pattern.get("checks") or [])
        + f'<p class="muted-text">Matcher keywords: {esc(keywords)}</p>'
    )


def render_patterns() -> None:
    render_page_head(
        "Reference",
        "Pattern library",
        "Twelve reusable failure patterns, P01 to P12. The Diagnosis Agent must pick a primary id from this list. Open a pattern to read its symptoms, causes, structural fixes and checks.",
    )
    st.text_input(
        "Search patterns",
        key="pattern_search",
        placeholder="e.g. hallucination, chunk, secret, startup, tenant",
        help="Search by pattern id, name, symptom, cause, fix or keyword.",
    )
    total = len(patterns.PATTERNS)
    query = str(st.session_state.get("pattern_search") or "").strip()
    filtered = [pattern for pattern in patterns.PATTERNS if _matches(pattern, query)]
    st.caption(f"Showing {len(filtered)} of {total} pattern(s).")

    if not filtered:
        render_empty_card(
            "No matching patterns",
            "No pattern matches this search. Try a shorter term such as hallucination, chunk, stale, secret or tenant.",
        )
        return

    for pattern in filtered:
        st.markdown(
            f'<div class="pattern-card"><div class="pc-head">'
            f'<span class="pid">{esc(pattern["id"])}</span>'
            f'<h4>{esc(pattern["name"])}</h4></div>'
            f'<p>{esc(pattern["summary"])}</p></div>',
            unsafe_allow_html=True,
        )
        with st.expander(f'{pattern["id"]} · {pattern["name"]}', expanded=False):
            st.markdown(_pattern_lists_html(pattern), unsafe_allow_html=True)

    st.caption(
        "The pattern library is fixed and deterministic. You can extend it in app/patterns.py by adding patterns, keywords and checks."
    )
