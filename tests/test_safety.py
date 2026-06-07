"""
Tests for engine.connector.safety — the read-only guard.

This is the most critical test file in the project.
If assert_readonly() fails, production data is at risk.
"""

import pytest
from engine.connector.safety import assert_readonly, safe_table_name


class TestAssertReadonly:
    """Verify that assert_readonly blocks all write operations."""

    def test_select_allowed(self):
        """Normal SELECT queries should pass."""
        assert_readonly("SELECT * FROM reports LIMIT 10")
        assert_readonly("SELECT COUNT(*) FROM sites WHERE zone_id = 1")
        assert_readonly(
            "SELECT r.id, s.name FROM reports r "
            "JOIN sites s ON r.site_id = s.id"
        )

    def test_select_with_subquery_allowed(self):
        """Complex SELECT with subqueries should pass."""
        assert_readonly("""
            SELECT s.name, sub.total
            FROM sites s
            JOIN (SELECT site_id, COUNT(*) as total FROM reports GROUP BY site_id) sub
                ON s.id = sub.site_id
        """)

    @pytest.mark.parametrize("dangerous_sql", [
        "INSERT INTO reports (id) VALUES (1)",
        "UPDATE reports SET status = 5 WHERE id = 1",
        "DELETE FROM reports WHERE id = 1",
        "DROP TABLE reports",
        "ALTER TABLE reports ADD COLUMN hack VARCHAR(255)",
        "CREATE TABLE evil (id INT)",
        "TRUNCATE TABLE reports",
        "REPLACE INTO reports (id) VALUES (1)",
        "GRANT ALL ON *.* TO 'hacker'@'%'",
        "EXECUTE sp_malicious",
        "MERGE INTO reports USING ...",
        "LOAD DATA INFILE '/etc/passwd' INTO TABLE reports",
    ])
    def test_write_operations_blocked(self, dangerous_sql):
        """Every write operation type must be blocked."""
        with pytest.raises(ValueError, match="SAFETY BLOCK"):
            assert_readonly(dangerous_sql)

    def test_mixed_case_blocked(self):
        """Case variations must still be caught."""
        with pytest.raises(ValueError, match="SAFETY BLOCK"):
            assert_readonly("InSeRt INTO reports VALUES (1)")

    def test_commented_write_blocked(self):
        """Write operations in SQL (not in comments) must be caught."""
        with pytest.raises(ValueError, match="SAFETY BLOCK"):
            assert_readonly("SELECT 1; DROP TABLE reports")

    def test_sql_comments_ignored(self):
        """Comments containing write keywords should NOT trigger blocks."""
        # This should pass — the INSERT is in a comment
        assert_readonly("SELECT * FROM reports -- INSERT test comment")


class TestSafeTableName:
    """Verify table name sanitization."""

    def test_valid_names(self):
        assert safe_table_name("reports") == "reports"
        assert safe_table_name("check_list_tasks") == "check_list_tasks"
        assert safe_table_name("holihealth.reports") == "holihealth.reports"

    @pytest.mark.parametrize("bad_name", [
        "'; DROP TABLE--",
        "reports; DELETE",
        "table name with spaces",
        "123_starts_with_number",
    ])
    def test_invalid_names_blocked(self, bad_name):
        with pytest.raises(ValueError, match="Invalid table name"):
            safe_table_name(bad_name)
