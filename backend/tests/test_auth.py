import smtplib
from urllib.parse import parse_qs, urlparse

import pytest
from redis.exceptions import ConnectionError

from app.api.v1 import auth
from app.core.config import settings
from app.core.rate_limit import enforce_auth_rate_limit
from app.main import app


def register(client):
    return client.post(
        '/api/v1/auth/register',
        json={
            'full_name': 'Jordan Lee',
            'email': 'jordan@example.com',
            'password': 'a-long-and-secure-passphrase',
            'business_name': 'Northside Clinic',
            'industry': 'Healthcare',
        },
    )


def test_registration_creates_account_and_business(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body['user']['email'] == 'jordan@example.com'
    assert body['user']['business']['name'] == 'Northside Clinic'
    assert body['access_token']
    assert 'voicedesk_refresh=' in response.headers['set-cookie']
    assert 'httponly' in response.headers['set-cookie'].lower()


def test_registration_validates_password_and_rejects_duplicate_email(client):
    short_password = client.post(
        '/api/v1/auth/register',
        json={
            'full_name': 'Jordan Lee',
            'email': 'jordan@example.com',
            'password': 'short',
            'business_name': 'Northside Clinic',
            'industry': 'Healthcare',
        },
    )
    assert short_password.status_code == 422
    assert register(client).status_code == 201
    duplicate = register(client)
    assert duplicate.status_code == 409


def test_login_and_protected_me_endpoint(client):
    register(client)
    response = client.post(
        '/api/v1/auth/login',
        json={'email': 'JORDAN@example.com', 'password': 'a-long-and-secure-passphrase'},
    )
    assert response.status_code == 200
    client.headers['Authorization'] = f"Bearer {response.json()['access_token']}"
    me = client.get('/api/v1/auth/me')
    assert me.status_code == 200
    assert me.json()['full_name'] == 'Jordan Lee'


def test_refresh_rotates_session_and_logout_revokes(client):
    register(client)
    old_cookie = client.cookies.get('voicedesk_refresh')
    refreshed = client.post('/api/v1/auth/refresh')
    assert refreshed.status_code == 200
    new_cookie = client.cookies.get('voicedesk_refresh')
    assert old_cookie != new_cookie

    client.cookies.clear()
    client.cookies.set('voicedesk_refresh', old_cookie, path='/api/v1/auth')
    replay = client.post('/api/v1/auth/refresh')
    assert replay.status_code == 401
    client.cookies.clear()
    client.cookies.set('voicedesk_refresh', new_cookie, path='/api/v1/auth')
    assert client.post('/api/v1/auth/logout').status_code == 200
    assert client.post('/api/v1/auth/refresh').status_code == 401


def test_password_reset_is_single_use_and_invalidates_sessions(client, monkeypatch):
    register(client)
    sent = {}

    def capture_email(email, url):
        sent['url'] = url

    monkeypatch.setattr(auth, 'send_password_reset_email', capture_email)
    requested = client.post('/api/v1/auth/forgot-password', json={'email': 'jordan@example.com'})
    assert requested.status_code == 200
    reset_token = parse_qs(urlparse(sent['url']).query)['token'][0]
    changed = client.post(
        '/api/v1/auth/reset-password',
        json={'token': reset_token, 'new_password': 'another-long-secure-passphrase'},
    )
    assert changed.status_code == 200
    assert client.post('/api/v1/auth/refresh').status_code == 401
    replay = client.post(
        '/api/v1/auth/reset-password',
        json={'token': reset_token, 'new_password': 'third-long-secure-passphrase'},
    )
    assert replay.status_code == 400
    login = client.post(
        '/api/v1/auth/login',
        json={'email': 'jordan@example.com', 'password': 'another-long-secure-passphrase'},
    )
    assert login.status_code == 200


def test_forgot_password_does_not_disclose_unknown_email(client):
    response = client.post('/api/v1/auth/forgot-password', json={'email': 'unknown@example.com'})
    assert response.status_code == 200
    assert response.json()['message'].startswith('If an account exists for that email')


@pytest.mark.parametrize(
    ('path', 'payload', 'expected_first_status'),
    [
        ('/api/v1/auth/login', {'email': 'unknown@example.com', 'password': 'long-enough-password'}, 401),
        (
            '/api/v1/auth/register',
            {
                'full_name': 'Jordan Lee',
                'email': 'limited@example.com',
                'password': 'a-long-and-secure-passphrase',
                'business_name': 'Northside Clinic',
                'industry': 'Healthcare',
            },
            201,
        ),
    ],
)
def test_login_and_registration_are_rate_limited(
    client,
    monkeypatch,
    path,
    payload,
    expected_first_status,
):
    class CounterStore:
        def __init__(self):
            self.counts = {}

        def eval(self, _script, _key_count, key, _window):
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key], 60

    monkeypatch.setattr('app.core.rate_limit.redis_client', CounterStore())
    monkeypatch.setattr(settings, 'auth_rate_limit_enabled', True)
    monkeypatch.setattr(settings, 'auth_rate_limit_requests', 1)
    app.dependency_overrides[enforce_auth_rate_limit] = enforce_auth_rate_limit

    first = client.post(path, json=payload)
    second = client.post(path, json=payload)

    assert first.status_code == expected_first_status
    assert second.status_code == 429
    assert second.headers['retry-after'] == '60'


def test_rate_limit_store_failure_fails_closed_without_logging_error_details(client, monkeypatch, caplog):
    class UnavailableStore:
        def eval(self, *_args):
            raise ConnectionError(535, b'private SMTP-like secret')

    monkeypatch.setattr('app.core.rate_limit.redis_client', UnavailableStore())
    monkeypatch.setattr(settings, 'auth_rate_limit_enabled', True)
    app.dependency_overrides[enforce_auth_rate_limit] = enforce_auth_rate_limit

    response = client.post(
        '/api/v1/auth/login',
        json={'email': 'unknown@example.com', 'password': 'long-enough-password'},
    )

    assert response.status_code == 503
    assert response.json()['detail'] == 'Authentication service temporarily unavailable'
    assert 'private SMTP-like secret' not in caplog.text
    assert 'event=auth_rate_limit_store_unavailable' in caplog.text


def test_password_reset_smtp_failure_is_generic_and_not_logged(client, monkeypatch, caplog):
    register(client)

    def fail_email(_email, _url):
        raise smtplib.SMTPAuthenticationError(535, b'credential rejected: private-value')

    monkeypatch.setattr(auth, 'send_password_reset_email', fail_email)
    response = client.post('/api/v1/auth/forgot-password', json={'email': 'jordan@example.com'})

    assert response.status_code == 200
    assert response.json()['message'].startswith('If an account exists for that email')
    assert 'private-value' not in caplog.text
    assert 'jordan@example.com' not in caplog.text
