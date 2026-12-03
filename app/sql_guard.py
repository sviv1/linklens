"""Guardrails for LLM-generated SQL. Only a single read-only SELECT over allow-listed views passes."""

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"click_facts"}
ALLOWED_SCHEMAS = {"", "public"}
DENIED_FUNCTIONS = {"set_config", "current_setting", "dblink", "lo_import", "lo_export", "query_to_xml"}
MAX_ROWS = 200

_FORBIDDEN_NODES = tuple(
    node
    for node in (
        getattr(exp, name, None)
        for name in ("Insert", "Update", "Delete", "Drop", "Create", "Alter", "AlterTable", "Merge",
                     "Command", "Into", "Lock", "Copy", "Grant", "TruncateTable")
    )
    if node is not None
)


class UnsafeQueryError(ValueError):
    pass


def _function_name(func: exp.Func) -> str:
    return (func.name if isinstance(func, exp.Anonymous) else func.sql_name()).lower()


def guard_sql(sql: str, max_rows: int = MAX_ROWS) -> str:
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except sqlglot.errors.ParseError as exc:
        raise UnsafeQueryError("Could not parse the generated SQL") from exc

    if len(statements) != 1:
        raise UnsafeQueryError("Exactly one SQL statement is allowed")
    tree = statements[0]
    if not isinstance(tree, exp.Select):
        raise UnsafeQueryError("Only SELECT queries are allowed")
    if tree.find(*_FORBIDDEN_NODES):
        raise UnsafeQueryError("Query contains a forbidden clause")

    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        name = table.name.lower()
        if name in cte_names:
            continue
        if table.db.lower() not in ALLOWED_SCHEMAS or name not in ALLOWED_TABLES:
            raise UnsafeQueryError(f"Table '{table.name}' is not allowed")

    for func in tree.find_all(exp.Func):
        fname = _function_name(func)
        if fname.startswith("pg_") or fname in DENIED_FUNCTIONS:
            raise UnsafeQueryError(f"Function '{fname}' is not allowed")

    # Wrapping guarantees a row cap no matter what LIMIT the model wrote.
    return f"SELECT * FROM ({tree.sql(dialect='postgres')}) AS q LIMIT {int(max_rows)}"
