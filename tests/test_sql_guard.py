import pytest

from app.sql_guard import MAX_ROWS, UnsafeQueryError, guard_sql


def test_allows_simple_aggregate():
    sql = guard_sql("SELECT device, count(*) FROM click_facts GROUP BY device")
    assert sql.startswith("SELECT * FROM (")
    assert sql.endswith(f"LIMIT {MAX_ROWS}")


def test_allows_cte_over_allowed_view():
    guard_sql("WITH m AS (SELECT * FROM click_facts WHERE device = 'mobile') SELECT code, count(*) FROM m GROUP BY code")


def test_row_cap_applies_even_with_large_limit():
    assert guard_sql("SELECT * FROM click_facts LIMIT 100000").endswith(f"LIMIT {MAX_ROWS}")


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM click_facts",
        "UPDATE links SET url = 'x'",
        "DROP TABLE links",
        "INSERT INTO links (url) VALUES ('x')",
        "SELECT * FROM links",
        "SELECT * FROM pg_catalog.pg_roles",
        "SELECT * FROM click_facts; DROP TABLE links",
        "SELECT pg_sleep(10)",
        "SELECT set_config('statement_timeout', '0', false)",
        "SELECT * INTO new_table FROM click_facts",
        "SELECT * FROM click_facts FOR UPDATE",
        "not sql at all )(",
        "",
    ],
)
def test_rejects_unsafe_queries(sql):
    with pytest.raises(UnsafeQueryError):
        guard_sql(sql)
