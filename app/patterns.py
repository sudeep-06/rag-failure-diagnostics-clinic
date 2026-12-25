"""Failure pattern library (P01-P12) and a simple keyword-based pattern matcher."""

from __future__ import annotations

import re
from typing import Any

PATTERNS: list[dict[str, Any]] = [
    {
        "id": "P01",
        "name": "Retrieval hallucination / grounding drift",
        "summary": "The answer confidently contradicts or ignores the retrieved documents.",
        "symptoms": [
            "The answer states facts that are absent from the retrieved context.",
            "The model ignores a clear instruction or source document.",
            "Citations do not support the claim.",
        ],
        "causes": [
            "The prompt does not require citations or abstention.",
            "The model relies on memory instead of the retrieved context.",
            "The retrieved context is buried or too long.",
        ],
        "fixes": [
            "Require answers to use only the numbered sources.",
            "Add an abstain rule for questions the sources cannot answer.",
            "Check each claim against its cited passage before returning the answer.",
        ],
        "checks": [
            "Ask a question the sources cannot answer and confirm the system abstains.",
            "Check that every claim has a cited source span.",
        ],
        "keywords": [
            "hallucinat",
            "contradicts",
            "ignores the context",
            "ignores context",
            "ignores retrieved",
            "ignores the retrieved",
            "invent",
            "made up",
            "makes up",
            "fabricat",
            "not in the context",
            "not in the retrieved",
            "bitcoin",
            "ungrounded",
            "grounding drift",
            "wrong citation",
            "cites wrong",
        ],
    },
    {
        "id": "P02",
        "name": "Chunk boundary or segmentation bug",
        "summary": "Relevant facts are split, truncated or mis-grouped across chunks.",
        "symptoms": [
            "A fact is split across two chunks and retrieval returns only half.",
            "Chunks start or end mid-sentence.",
            "Tables or headings are separated from their content.",
            "Important context is truncated.",
        ],
        "causes": [
            "Fixed-size character splitting ignores sentence and section structure.",
            "The chunk size is too small or too large.",
            "There is no overlap between chunks.",
        ],
        "fixes": [
            "Split on headings, sections and sentence boundaries.",
            "Add a small overlap and keep parent headings with child chunks.",
            "Store parent section ids so the full section can be fetched.",
        ],
        "checks": [
            "Spot-check chunks for sentences cut in half.",
            "Run retrieval on a fact that spans a boundary.",
        ],
        "keywords": [
            "chunk",
            "chunks",
            "chunking",
            "split",
            "segmentation",
            "truncat",
            "cut off",
            "mid-sentence",
            "boundary",
            "overlap",
            "broken sentence",
            "table split",
        ],
    },
    {
        "id": "P03",
        "name": "Embedding mismatch / semantic vs vector distance",
        "summary": "Vector similarity does not match true semantic relevance.",
        "symptoms": [
            "The top vector matches look unrelated to the question.",
            "Keyword search works better than semantic search.",
            "Similar things get low similarity scores.",
            "Different languages or jargon fail.",
        ],
        "causes": [
            "The embedding model is weak for the domain or language.",
            "Queries and documents use different embedding models or prompts.",
            "Only vector search is used, without keyword backup.",
        ],
        "fixes": [
            "Use the same embedding model for documents and queries, then re-index after a change.",
            "Add hybrid retrieval that combines vector and keyword scores.",
            "Evaluate retrieval with a labelled question set.",
        ],
        "checks": [
            "Compare vector-only results with keyword results on ten real questions.",
            "Check that the embedding model version is stored with the index.",
        ],
        "keywords": [
            "embedding",
            "embeddings",
            "vector",
            "similarity",
            "cosine",
            "semantic",
            "nearest neighbor",
            "irrelevant results",
            "wrong results",
            "retrieval quality",
            "wrong documents retrieved",
        ],
    },
    {
        "id": "P04",
        "name": "Index skew or staleness",
        "summary": "The index returns old or missing data relative to the source of truth.",
        "symptoms": [
            "The system answers with old prices, policies or versions.",
            "New documents do not appear in answers.",
            "Deleted content is still returned.",
            "Different regions or shards return different answers.",
        ],
        "causes": [
            "Index updates fail, lag or run on a slow schedule.",
            "There is no version or timestamp on indexed documents.",
            "Re-indexing is manual or partial.",
        ],
        "fixes": [
            "Re-index changed documents from an event stream or change feed and record versions.",
            "Filter stale chunks by timestamp at query time.",
            "Add an index freshness check to monitoring.",
        ],
        "checks": [
            "Update one document and confirm the next answer uses the new text.",
            "Query a deleted document and confirm it no longer appears.",
        ],
        "keywords": [
            "stale",
            "outdated",
            "old data",
            "index skew",
            "not updated",
            "reindex",
            "freshness",
            "sync",
            "deleted document",
            "missing document",
            "new document",
            "index lag",
        ],
    },
    {
        "id": "P05",
        "name": "Query rewriting or router misalignment",
        "summary": "The router or rewriter sends queries to the wrong tool or dataset.",
        "symptoms": [
            "The system searches the wrong dataset or tool.",
            "The rewritten query loses the user's intent.",
            "Simple questions work but multi-part questions fail.",
            "The router chooses the wrong workflow.",
        ],
        "causes": [
            "The router prompt is vague or lacks examples.",
            "The query rewrite removes names, dates or filters.",
            "Tool and dataset descriptions overlap.",
        ],
        "fixes": [
            "Add a small labelled routing set and test the router against it.",
            "Keep entities, filters and constraints in the rewritten query.",
            "Log the router decision and the rewritten query for every request.",
        ],
        "checks": [
            "Replay 20 real questions and review the router decisions.",
            "Compare the rewritten query with the original intent.",
        ],
        "keywords": [
            "router",
            "routing",
            "rewrite",
            "rewriting",
            "query rewrite",
            "misrouted",
            "wrong tool",
            "wrong dataset",
            "intent",
            "wrong workflow",
        ],
    },
    {
        "id": "P06",
        "name": "Long-chain reasoning drift",
        "summary": "Multi-step tasks gradually forget earlier constraints or goals.",
        "symptoms": [
            "Early constraints are forgotten after several steps.",
            "The answer drifts from the original goal.",
            "Multi-step tasks repeat work or skip steps.",
            "The state grows until instructions conflict.",
        ],
        "causes": [
            "The whole transcript is sent at every step.",
            "No explicit plan or state object is kept.",
            "Sub-agents summarize away important details.",
        ],
        "fixes": [
            "Keep a compact structured state with the goal, constraints and open tasks.",
            "Re-anchor each step to the original goal and constraints.",
            "Summarize step outputs into the state instead of appending raw text.",
        ],
        "checks": [
            "Run a five-step task and check that step five still follows the first constraint.",
            "Inspect the state passed to each step.",
        ],
        "keywords": [
            "long chain",
            "multi-step",
            "multi step",
            "forgets",
            "forgot",
            "drift",
            "earlier constraint",
            "loses track",
            "original goal",
            "step by step",
            "agent loop",
            "iterations",
        ],
    },
    {
        "id": "P07",
        "name": "Tool-call misuse or ungrounded tools",
        "summary": "Tools are called with wrong arguments or without proper grounding.",
        "symptoms": [
            "Tools get wrong arguments or invalid ids.",
            "The model calls a tool when it should answer, or answers when it should call a tool.",
            "Tool results are ignored or misread.",
            "Side effects happen twice.",
        ],
        "causes": [
            "Tool schemas and descriptions are vague.",
            "There is no argument validation before execution.",
            "There is no retry or idempotency policy.",
        ],
        "fixes": [
            "Tighten tool schemas, add examples and validate arguments before the call.",
            "Return clear error messages so the model can correct its call.",
            "Add idempotency keys and a limit on repeated calls.",
        ],
        "checks": [
            "Review a sample of tool calls and check each argument against the schema.",
            "Force validation failures and confirm the model recovers.",
        ],
        "keywords": [
            "tool call",
            "tool-call",
            "tool misuse",
            "function call",
            "wrong arguments",
            "arguments",
            "ungrounded tool",
            "calls the wrong tool",
            "api call",
            "side effect",
        ],
    },
    {
        "id": "P08",
        "name": "Session memory leak or missing context",
        "summary": "Conversation loses important facts between turns or sessions.",
        "symptoms": [
            "The assistant forgets facts from earlier turns.",
            "A new session sees another user's context.",
            "Conversation summaries drop key details.",
            "Context is missing after a restart.",
        ],
        "causes": [
            "History is truncated, overwritten or not stored per session.",
            "Session ids collide or global state is shared.",
            "Summaries discard constraints and ids.",
        ],
        "fixes": [
            "Store conversation state per session with explicit ids and expiry.",
            "Persist structured facts separately from raw chat history.",
            "Reload state from the store on every request instead of process memory.",
        ],
        "checks": [
            "Restart the service mid-conversation and continue the chat.",
            "Run two sessions at once and confirm their contexts do not mix.",
        ],
        "keywords": [
            "memory",
            "session",
            "previous turn",
            "conversation",
            "context lost",
            "between turns",
            "history",
            "chat history",
            "multi-turn",
            "forgets earlier",
            "state lost",
        ],
    },
    {
        "id": "P09",
        "name": "Evaluation blind spots",
        "summary": "The system passes tests but fails on real incidents or edge cases.",
        "symptoms": [
            "Tests and benchmarks pass but real users hit failures.",
            "No test covers a common edge case.",
            "Metrics hide errors in a subgroup.",
            "Fixes cause silent regressions.",
        ],
        "causes": [
            "Evaluation uses only easy or synthetic questions.",
            "There is no regression set tied to past incidents.",
            "Only one end-to-end score is tracked.",
        ],
        "fixes": [
            "Add every real incident to a regression set with expected evidence.",
            "Score retrieval, grounding and answer quality separately.",
            "Test edge cases such as unknown answers, updates and long inputs.",
        ],
        "checks": [
            "Run the regression set on every change.",
            "Check per-category scores, not only the average.",
        ],
        "keywords": [
            "evaluation",
            "eval",
            "evals",
            "benchmark",
            "tests pass",
            "blind spot",
            "edge case",
            "regression",
            "no tests",
            "metrics",
            "quality check",
        ],
    },
    {
        "id": "P10",
        "name": "Startup ordering / dependency not ready",
        "summary": "Services crash or return 5xx during the first minutes after deploy.",
        "symptoms": [
            "The service returns 5xx errors for the first minutes after deploy.",
            "Connection timeouts appear right after boot, then disappear.",
            "Workers start before the database or vector store is ready.",
            "Local compose works but Kubernetes or cloud fails.",
        ],
        "causes": [
            "There is no readiness or health gate before serving traffic.",
            "There is no retry with backoff on the first connection.",
            "The deployment has no dependency order.",
        ],
        "fixes": [
            "Add readiness probes and retry startup connections with backoff.",
            "Block traffic until required dependencies are healthy.",
            "Use ordered startup and health checks in orchestration.",
        ],
        "checks": [
            "Deploy from cold and watch the first two minutes for errors.",
            "Stop the vector store and check that the health endpoint reports not ready.",
        ],
        "keywords": [
            "startup",
            "start up",
            "boot",
            "first minutes",
            "right after deploy",
            "fresh deploy",
            "5xx",
            "500 error",
            "500 errors",
            "connection timeout",
            "race",
            "dependency",
            "kubernetes",
            "readiness",
            "disappear after",
            "first few minutes",
        ],
    },
    {
        "id": "P11",
        "name": "Config or secrets drift across environments",
        "summary": "It works locally but breaks in staging or production because of settings.",
        "symptoms": [
            "It works locally but fails in staging or production.",
            "Missing environment variable or secret errors appear after deploy.",
            "Feature flags or endpoints differ across environments.",
            "A secret was rotated in one place only.",
        ],
        "causes": [
            "Configuration is manual and undocumented.",
            "There is no startup validation of required settings.",
            "Environment values differ silently.",
        ],
        "fixes": [
            "Validate required configuration at startup and fail fast with a clear error.",
            "Version and share config with the service and use a secret manager.",
            "Add a deployment checklist or smoke test after deploy.",
        ],
        "checks": [
            "Compare required env vars across local, staging and production.",
            "Deploy with a missing variable and confirm a clear startup error.",
        ],
        "keywords": [
            "config",
            "configuration",
            "environment variable",
            "env var",
            "secret",
            "missing secret",
            "works locally",
            "works on my machine",
            "production only",
            "staging",
            ".env",
            "settings drift",
            "missing config",
        ],
    },
    {
        "id": "P12",
        "name": "Multi-tenant or multi-agent interference",
        "summary": "Requests or agents overwrite each other's state or resources.",
        "symptoms": [
            "One tenant sees another tenant's data.",
            "Agents overwrite shared state or memory.",
            "Results depend on who else is running at the same time.",
            "A shared tool or cache returns another request's result.",
        ],
        "causes": [
            "Global or process-level state is shared across requests.",
            "The tenant id is missing from filters, keys or cache keys.",
            "Agents share a mutable scratchpad.",
        ],
        "fixes": [
            "Pass tenant and request ids through every query, cache key and tool call.",
            "Give each agent or request its own state object.",
            "Enforce tenant filters at the data layer and add isolation tests.",
        ],
        "checks": [
            "Run two tenants or agents at once and inspect outputs for leakage.",
            "Check that caches and vector filters include the tenant id.",
        ],
        "keywords": [
            "multi-tenant",
            "multi tenant",
            "tenant",
            "tenants",
            "overwrite",
            "interference",
            "shared state",
            "cross-tenant",
            "global state",
            "isolation",
            "session mix",
            "agents share",
            "concurrent",
        ],
    },
]

PATTERN_LOOKUP: dict[str, dict[str, Any]] = {pattern["id"]: pattern for pattern in PATTERNS}
PATTERN_IDS: tuple[str, ...] = tuple(pattern["id"] for pattern in PATTERNS)


def resolve_pattern_id(value: Any) -> str:
    """Turn a model value like 'P01', 'p1', '1' or a pattern name into a canonical id."""
    if value is None:
        return ""
    text = re.sub(r"\s+", " ", str(value)).strip()
    if not text:
        return ""
    upper = text.upper()
    if upper in PATTERN_LOOKUP:
        return upper
    match = re.search(r"P\s*0*(\d{1,2})", upper)
    if match:
        candidate = f"P{int(match.group(1)):02d}"
        return candidate if candidate in PATTERN_LOOKUP else ""
    match = re.fullmatch(r"0*(\d{1,2})", upper)
    if match:
        candidate = f"P{int(match.group(1)):02d}"
        return candidate if candidate in PATTERN_LOOKUP else ""
    lowered = text.lower()
    best = ""
    best_len = 0
    for pattern in PATTERNS:
        name = pattern["name"].lower()
        parts = [part.strip() for part in name.split("/") if part.strip()]
        for part in parts:
            if len(part) >= 8 and part in lowered and len(part) > best_len:
                best = pattern["id"]
                best_len = len(part)
    return best


def suggest_patterns(text: str, limit: int = 3) -> list[dict[str, Any]]:
    """Return keyword-based pattern hints, highest score first.

    This is a deterministic helper for the agent and the UI. It is not a
    diagnosis on its own.
    """
    lowered = " ".join(str(text or "").lower().split())
    if not lowered:
        return []
    scored: list[tuple[int, int, list[str], dict[str, Any]]] = []
    for order, pattern in enumerate(PATTERNS):
        matched: list[str] = []
        for keyword in pattern.get("keywords", []):
            term = keyword.lower()
            if term and term in lowered and term not in matched:
                matched.append(term)
        if matched:
            scored.append((len(matched), -order, matched, pattern))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    hints: list[dict[str, Any]] = []
    for score, _, matched, pattern in scored[: max(1, limit)]:
        hints.append(
            {
                "id": pattern["id"],
                "name": pattern["name"],
                "summary": pattern["summary"],
                "score": score,
                "matched": matched[:6],
            }
        )
    return hints


def pattern_context() -> str:
    """Compact pattern catalogue text for prompts."""
    return "\n".join(
        f"{pattern['id']}: {pattern['name']} — {pattern['summary']}" for pattern in PATTERNS
    )


def pattern_detail(pattern_id: str) -> dict[str, Any] | None:
    return PATTERN_LOOKUP.get(str(pattern_id or "").upper())


def clean_pattern_list(values: Any, exclude: str = "") -> list[str]:
    """Normalize a list of pattern ids and remove duplicates and the primary id."""
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple)):
        return []
    result: list[str] = []
    for item in values:
        if isinstance(item, dict):
            item = item.get("id") or item.get("pattern") or item.get("pattern_id")
        resolved = resolve_pattern_id(item)
        if resolved and resolved != exclude and resolved not in result:
            result.append(resolved)
        if len(result) >= 2:
            break
    return result
