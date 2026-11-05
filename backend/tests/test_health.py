import asyncio
from unittest.mock import Mock

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError
from sqlalchemy.exc import OperationalError

from app.main import app, handle_unexpected_error, readiness_check

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_v1_health_endpoint() -> None:
    response = client.get('/api/v1/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_readiness_endpoint_checks_database_connection():
    db = Mock()
    rate_limit_store = Mock()

    assert readiness_check(db, rate_limit_store) == {
        'status': 'ok',
        'database': 'available',
        'rate_limit_store': 'available',
    }
    db.execute.assert_called_once()
    rate_limit_store.ping.assert_called_once()


def test_readiness_endpoint_logs_database_failure_and_returns_503(caplog):
    db = Mock()
    rate_limit_store = Mock()
    db.execute.side_effect = OperationalError('SELECT 1', {}, RuntimeError('offline'))

    with pytest.raises(HTTPException) as error:
        readiness_check(db, rate_limit_store)
    assert error.value.status_code == 503
    assert error.value.detail == 'Database unavailable'
    assert 'event=database_readiness_failed' in caplog.text
    assert 'offline' not in caplog.text
    rate_limit_store.ping.assert_not_called()


def test_readiness_endpoint_returns_503_if_rate_limit_store_is_unavailable(caplog):
    db = Mock()
    rate_limit_store = Mock()
    rate_limit_store.ping.side_effect = ConnectionError('sensitive backend details')

    with pytest.raises(HTTPException) as error:
        readiness_check(db, rate_limit_store)
    assert error.value.status_code == 503
    assert error.value.detail == 'Rate limit service unavailable'
    assert 'event=rate_limit_store_readiness_failed' in caplog.text
    assert 'sensitive backend details' not in caplog.text


def test_unexpected_errors_are_logged_and_return_sanitized_detail(caplog):
    request = Request({
        'type': 'http',
        'http_version': '1.1',
        'method': 'GET',
        'scheme': 'http',
        'path': '/api/v1/test',
        'raw_path': b'/api/v1/test',
        'query_string': b'token=private-jwt',
        'headers': [],
        'client': ('testclient', 50000),
        'server': ('testserver', 80),
        'route': type('Route', (), {'path': '/api/v1/test'})(),
    })

    response = asyncio.run(handle_unexpected_error(request, RuntimeError('private database details')))

    assert response.status_code == 500
    assert response.body == b'{"detail":"An unexpected server error occurred."}'
    assert 'event=api_unhandled_exception method=GET path=/api/v1/test error_type=RuntimeError' in caplog.text
    assert 'private database details' not in caplog.text
    assert 'private-jwt' not in caplog.text
