# Test Results

To run the tests, use this command from the project root:

```bash
pytest -c backend/pytest.ini backend/tests
```

I wrote tests for:

- Login and registration
- Role permissions
- Creating, updating and deleting projects
- Creating and assigning tasks
- Invalid input
- Blocking access to another user's tasks

## Latest run

I ran the tests with Python 3.12.10.

```text
collected 8 items
........                                   [100%]
8 passed, 45 warnings in 7.81s
```

All 8 tests passed. There were 45 warnings, but none of the tests failed.