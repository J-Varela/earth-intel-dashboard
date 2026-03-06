# Testing Guide

## Overview

This directory contains comprehensive unit and integration tests for the Earth Intel Dashboard backend.

## Test Structure

```
tests/
├── __init__.py                     # Test package initialization
├── conftest.py                     # Shared fixtures and configuration
├── test_earthquake_service.py      # Tests for USGS API service
├── test_earthquake_stream.py       # Tests for background worker
├── test_health.py                  # Tests for health check endpoint
├── test_models.py                  # Tests for database models
└── test_websocket_manager.py       # Tests for WebSocket broadcasting
```

## Running Tests

### Install Test Dependencies

```bash
pip install -r requirements.txt
```

### Run All Tests

```bash
pytest
```

### Run Specific Test File

```bash
pytest tests/test_earthquake_service.py
```

### Run Specific Test Class or Function

```bash
# Run a specific test class
pytest tests/test_earthquake_service.py::TestFetchUSGSHour

# Run a specific test function
pytest tests/test_earthquake_service.py::TestFetchUSGSHour::test_fetch_usgs_hour_success
```

### Run Tests by Marker

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run all except slow tests
pytest -m "not slow"
```

### Run Tests with Coverage

```bash
# Generate coverage report
pytest --cov=src/app --cov-report=html

# View coverage report
# Open htmlcov/index.html in your browser
```

### Run Tests in Verbose Mode

```bash
pytest -v
```

### Run Tests with Output

```bash
# Show print statements and logging
pytest -s
```

## Test Categories

### Unit Tests (`@pytest.mark.unit`)
- Fast, isolated tests
- Mock external dependencies
- Test individual functions and classes
- Should run in < 1 second each

### Integration Tests (`@pytest.mark.integration`)
- Test component interactions
- May use real database connections
- Test API endpoints with TestClient
- May take longer to run

### Slow Tests (`@pytest.mark.slow`)
- Tests that take > 1 second
- Performance tests
- Load tests
- Excluded from default runs

## Test Fixtures

### Common Fixtures (from `conftest.py`)

- **`test_db`**: In-memory SQLite database for testing
- **`client`**: FastAPI TestClient with test database
- **`sample_usgs_geojson`**: Sample USGS API response data
- **`sample_earthquake_data`**: Sample parsed earthquake records
- **`mock_websocket`**: Mock WebSocket connection

### Using Fixtures

```python
def test_example(test_db, sample_earthquake_data):
    """Test using fixtures."""
    for data in sample_earthquake_data:
        earthquake = Earthquake(**data)
        test_db.add(earthquake)
    test_db.commit()
    
    count = test_db.query(Earthquake).count()
    assert count == len(sample_earthquake_data)
```

## Writing New Tests

### Unit Test Template

```python
import pytest

@pytest.mark.unit
class TestMyFeature:
    """Tests for MyFeature."""
    
    def test_basic_functionality(self):
        """Test basic feature works."""
        result = my_function()
        assert result == expected_value
    
    def test_error_handling(self):
        """Test error handling."""
        with pytest.raises(ValueError):
            my_function(invalid_input)
```

### Async Test Template

```python
import pytest

@pytest.mark.asyncio
async def test_async_feature():
    """Test async function."""
    result = await my_async_function()
    assert result is not None
```

### Mock External API Template

```python
from unittest.mock import patch, AsyncMock

@pytest.mark.asyncio
async def test_with_mock_api():
    """Test with mocked external API."""
    with patch("module.api_call") as mock_call:
        mock_call.return_value = {"data": "test"}
        result = await function_that_calls_api()
        assert result["data"] == "test"
```

## Coverage Goals

- **Overall Coverage**: > 80%
- **Critical Paths**: > 90% (services, models, workers)
- **Edge Cases**: Test error conditions and boundary cases

## Continuous Integration

Tests run automatically on:
- Every commit (if CI/CD is configured)
- Pull requests
- Before deployment

## Troubleshooting

### Tests Fail Locally But Pass in CI

- Check Python version matches CI
- Ensure all dependencies are installed
- Check for environment-specific issues

### Database Tests Fail

- Verify SQLAlchemy models are imported
- Check that `Base.metadata` includes all models
- Ensure test database is properly isolated

### Async Tests Timeout

- Check for missing `@pytest.mark.asyncio` decorator
- Verify `asyncio_mode = auto` in pytest.ini
- Look for deadlocks in async code

### Import Errors

- Ensure `src/` is in Python path (handled by conftest.py)
- Check that `__init__.py` files exist in all packages
- Verify relative imports are correct

## Best Practices

1. **Test Naming**: Use descriptive names that explain what is being tested
2. **One Assertion Focus**: Each test should verify one specific behavior
3. **Arrange-Act-Assert**: Structure tests clearly (setup, execute, verify)
4. **Mock External Dependencies**: Don't make real API calls or use production databases
5. **Fast Tests**: Keep unit tests fast (< 100ms) for quick feedback
6. **Isolated Tests**: Tests should not depend on each other
7. **Clean Up**: Use fixtures to ensure proper setup and teardown

## Example Test Execution Output

```bash
$ pytest -v

tests/test_earthquake_service.py::TestFetchUSGSHour::test_fetch_usgs_hour_success PASSED
tests/test_earthquake_service.py::TestFetchUSGSHour::test_fetch_usgs_hour_network_error PASSED
tests/test_earthquake_service.py::TestParseQuakes::test_parse_quakes_success PASSED
tests/test_health.py::TestHealthEndpoint::test_health_check_success PASSED
tests/test_models.py::TestEarthquakeModel::test_create_earthquake PASSED
tests/test_websocket_manager.py::TestWebSocketManager::test_connect PASSED

==================== 42 passed in 2.34s ====================
```

## Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [pytest-asyncio Documentation](https://pytest-asyncio.readthedocs.io/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [SQLAlchemy Testing](https://docs.sqlalchemy.org/en/14/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)
