from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
LARGE = FIXTURES / "{{fixture}}.csv"


@pytest.fixture(scope="session")
def large_csv() -> Path:
    if not LARGE.exists():
        pytest.fail(
            f"Fixture {LARGE.relative_to(FIXTURES.parent.parent)} is missing. Large fixtures are not "
            "committed; they live in the team fixtures bucket.\n"
            "Fetch them with:\n\n"
            "    python tools/fetch_fixtures.py\n\n"
            "The script signs the download with your local AWS profile (~/.aws/credentials).",
            pytrace=False,
        )
    return LARGE
