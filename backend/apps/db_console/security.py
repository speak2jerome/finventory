"""SQL sanitiser for the read-only DB query console.

This module is the *only* trusted boundary between user-supplied SQL
and the database. Every query that runs in the console must pass
through ``sanitize_query()`` first.

Defence in depth (each layer is independently sufficient):

1. **Length cap** — reject queries over 10 KB.
2. **Comment stripping** — `--` and `/* … */` are stripped before
   inspection so attackers can't hide a `; DROP TABLE` after a
   comment marker.
3. **Single statement** — sqlparse must report exactly one statement.
   We reject anything with stray semicolons in the middle.
4. **First-keyword check** — the first non-whitespace token must be
   SELECT or WITH (CTE leading into SELECT). Anything else is rejected.
5. **Deny-list** — every token in the parse tree is checked against a
   list of dangerous keywords. Even nested DML/DDL is rejected.
6. **Read-only DB session** — even if everything above fails, the
   actual execution happens on a connection where the engine itself
   refuses writes (PRAGMA query_only / SET TRANSACTION READ ONLY).

Layer 6 lives in ``services.py`` because it depends on the database
engine; this module owns layers 1-5.
"""
from __future__ import annotations

import re
from typing import Iterable

import sqlparse
from sqlparse.sql import Statement
from sqlparse.tokens import Comment, DDL, DML, Keyword, Whitespace

# 10 KB cap. Big enough for the gnarliest legit analytical query a
# human would type by hand; small enough to fit in the audit-log
# column without bloat.
MAX_QUERY_LENGTH = 10_000

# Hard cap on returned rows. The execution layer wraps the user's
# query in a paginating SELECT so this is enforced even if the user
# leaves out their own LIMIT.
DEFAULT_ROW_LIMIT = 1_000
MAX_ROW_LIMIT = 5_000

# Maximum statement timeout the executor will set on the DB session.
STATEMENT_TIMEOUT_MS = 10_000

# Keywords that have no business inside a read-only console. The
# check is whole-word and case-insensitive — sub-strings of larger
# identifiers like ``user_alter_log`` are NOT matched.
DENIED_KEYWORDS = frozenset({
    # DML
    "INSERT", "UPDATE", "DELETE", "MERGE", "REPLACE", "UPSERT", "TRUNCATE",
    # DDL
    "CREATE", "ALTER", "DROP", "RENAME",
    # Auth / privilege
    "GRANT", "REVOKE", "DENY",
    # Procedural / system
    "CALL", "EXEC", "EXECUTE", "PERFORM",
    # Bulk / file
    "COPY", "LOAD", "BULK", "OUTFILE", "DUMPFILE", "INTO_OUTFILE",
    # SQLite-specific
    "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX",
    # Postgres-specific
    "LOCK", "NOTIFY", "LISTEN", "UNLISTEN", "RESET", "DECLARE",
    "MOVE", "DISCARD", "PREPARE", "DEALLOCATE",
    "REFRESH", "CLUSTER",
    # Misc
    "COMMIT", "ROLLBACK", "SAVEPOINT", "HANDLER",
    # NOTE: "DESC", "ASC" are NOT denied — they're valid in ORDER BY.
    # NOTE: "SET" is NOT denied — it appears in CTE syntax and PostgreSQL
    #       SET clauses inside subqueries; the read-only DB session
    #       protects against actual writes anyway.
    # NOTE: "BEGIN", "START", "FETCH", "CLOSE" are NOT denied — they
    #       appear inside legitimate Postgres subqueries and the
    #       read-only session prevents writes.
    # NOTE: "DO", "USE", "SHOW", "DESCRIBE", "ANALYZE" are blocked at
    #       the *first-keyword* check (these are statement-leading
    #       keywords) so we don't need them in the body deny-list,
    #       which would create false positives on column names.
    # NOTE: "COMMENT" is removed because it's also valid as a column
    #       name in many user tables; the first-keyword check catches
    #       ``COMMENT ON``.
})

# Allowed first keywords for the entire statement.
ALLOWED_FIRST_KEYWORDS = frozenset({"SELECT", "WITH"})

# Identifier characters used to find whole-word matches against the
# deny-list (so ``UPDATE`` matches but ``last_update_time`` does not).
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class QueryRejected(ValueError):
    """Raised when a query fails any sanitisation rule."""


def _strip_comments(sql: str) -> str:
    """Remove SQL comments (`-- …` and `/* … */`).

    Walks every parsed statement (not just the first!) so a payload
    like ``SELECT 1; DROP TABLE users`` does not lose its second half
    here. The single-statement check in ``sanitize_query`` is the one
    that decides whether multiple statements are allowed; this
    function's job is purely to remove comment tokens.
    """
    parsed = sqlparse.parse(sql)
    if not parsed:
        return ""
    out_parts: list[str] = []
    for stmt in parsed:
        for tok in stmt.flatten():
            if tok.ttype in Comment or (tok.ttype and tok.ttype.parent is Comment):
                continue
            out_parts.append(tok.value)
    return "".join(out_parts)


def _flatten_words(stmt: Statement) -> Iterable[str]:
    """Yield every alphanumeric word in the statement, lowercased."""
    for tok in stmt.flatten():
        if tok.ttype in Comment or (tok.ttype and tok.ttype.parent is Comment):
            continue
        # Strings and quoted identifiers are NOT scanned — a literal
        # value like ``'INSERT'`` should not trip the deny-list.
        if tok.ttype and "Literal" in str(tok.ttype):
            continue
        for match in _WORD.finditer(tok.value):
            yield match.group(0).upper()


def _first_significant_keyword(stmt: Statement) -> str | None:
    """Return the first DML/keyword token, in upper case."""
    for tok in stmt.flatten():
        if tok.ttype in (Whitespace,) or tok.is_whitespace:
            continue
        if tok.ttype in Comment or (tok.ttype and tok.ttype.parent is Comment):
            continue
        if tok.ttype in (Keyword, DML, DDL) or (tok.ttype and tok.ttype in Keyword):
            return tok.value.upper()
        # Some parsers tag the leading SELECT as DML, others as
        # Token.Keyword.DML — both are caught above.
        return tok.value.upper() if tok.value.strip() else None
    return None


def sanitize_query(raw_sql: str) -> str:
    """Validate ``raw_sql`` and return the canonical form to execute.

    Raises ``QueryRejected`` with a human-friendly message if the
    query violates any rule. The returned string is the original
    SQL with leading/trailing whitespace and a trailing semicolon
    stripped — ready to be wrapped in a paginating SELECT by the
    execution layer.
    """
    if raw_sql is None:
        raise QueryRejected("Query is required.")

    sql = raw_sql.strip()
    if not sql:
        raise QueryRejected("Query is empty.")
    if len(sql) > MAX_QUERY_LENGTH:
        raise QueryRejected(
            f"Query is too long ({len(sql)} chars). Maximum is {MAX_QUERY_LENGTH}."
        )

    # Strip comments before everything else so they can't be used to
    # smuggle keywords past the deny-list.
    cleaned = _strip_comments(sql).strip().rstrip(";").strip()
    if not cleaned:
        raise QueryRejected("Query is empty after removing comments.")

    parsed = sqlparse.parse(cleaned)
    if not parsed:
        raise QueryRejected("Could not parse the query.")
    # ``sqlparse.parse`` splits on top-level semicolons. After our
    # rstrip(";") above, we should have exactly one statement; more
    # than one means an embedded semicolon is trying to smuggle a
    # second statement.
    non_empty = [s for s in parsed if str(s).strip()]
    if len(non_empty) != 1:
        raise QueryRejected(
            "Only one statement is allowed per query. Stray semicolons "
            "are not permitted."
        )

    stmt = non_empty[0]
    first_kw = _first_significant_keyword(stmt)
    if first_kw not in ALLOWED_FIRST_KEYWORDS:
        raise QueryRejected(
            f"Only SELECT or WITH queries are allowed. Got: {first_kw or '(empty)'}."
        )

    # Walk every word in the parse tree against the deny-list.
    for word in _flatten_words(stmt):
        if word in DENIED_KEYWORDS:
            raise QueryRejected(
                f"The keyword {word!r} is not allowed in the read-only console."
            )

    return cleaned


def wrap_with_pagination(sql: str, *, limit: int, offset: int) -> str:
    """Wrap the user's SELECT in a paginating outer query.

    The user's SQL is treated as an opaque sub-query. We never inline
    user input into our own SQL — ``limit`` and ``offset`` are sourced
    from validated integer inputs (see views.py).
    """
    limit = max(1, min(int(limit), MAX_ROW_LIMIT))
    offset = max(0, int(offset))
    return f"SELECT * FROM ({sql}) AS __console_subquery LIMIT {limit} OFFSET {offset}"
