import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_db
from app.main import app
from app.models import (
    Appointment,
    Business,
    Customer,
    FAQ,
    PasswordResetToken,
    ReceptionistSettings,
    RefreshSession,
    User,
)


@pytest.fixture(scope='module')
def postgres_client():
    database_url = os.environ.get('VOICEDESK_TEST_DATABASE_URL')
    if not database_url:
        pytest.skip('Set VOICEDESK_TEST_DATABASE_URL to run real PostgreSQL integration tests')

    url = make_url(database_url)
    if url.drivername != 'postgresql+psycopg' or url.database != 'voicedesk_test':
        pytest.fail('Integration tests require a PostgreSQL database named exactly voicedesk_test')

    engine = create_engine(database_url, pool_pre_ping=True)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with engine.connect() as connection:
        assert connection.scalar(text('SELECT current_database()')) == 'voicedesk_test'
        migration = connection.scalar(text('SELECT version_num FROM alembic_version'))
        assert migration == '20261124_08', 'Apply all Alembic migrations before integration testing'

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db
    try:
        yield engine, TestClient(app)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        engine.dispose()


def test_postgres_auth_crud_tenant_isolation_and_client_restart(postgres_client, caplog):
    engine, client = postgres_client
    run_id = uuid4().hex
    owner_a_email = f'phase5-postgres-{run_id}-a@example.com'
    owner_b_email = f'phase5-postgres-{run_id}-b@example.com'
    password = 'phase5-postgres-test-password'

    def headers(access_token: str) -> dict[str, str]:
        return {'Authorization': f'Bearer {access_token}'}

    def register(email: str, name: str) -> dict:
        response = client.post(
            '/api/v1/auth/register',
            json={
                'full_name': 'Phase 5 PostgreSQL Test',
                'email': email,
                'password': password,
                'business_name': name,
                'industry': 'Healthcare',
            },
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert 'password' not in body
        assert 'password_hash' not in body
        assert body['user']['email'] == email
        return body

    try:
        assert client.get('/health/ready').json() == {
            'status': 'ok',
            'database': 'available',
            'rate_limit_store': 'available',
        }

        owner_a = register(owner_a_email, f'Phase 5 A {run_id[:8]}')
        owner_b = register(owner_b_email, f'Phase 5 B {run_id[:8]}')
        login = client.post(
            '/api/v1/auth/login',
            json={'email': owner_a_email, 'password': password},
        )
        assert login.status_code == 200
        token_a = login.json()['access_token']
        token_b = owner_b['access_token']

        business = client.put(
            '/api/v1/business',
            headers=headers(token_a),
            json={
                'description': 'PostgreSQL integration test',
                'contact_email': f'frontdesk-{run_id}@example.com',
                'timezone': 'America/Chicago',
            },
        )
        assert business.status_code == 200
        assert business.json()['description'] == 'PostgreSQL integration test'
        other_business = client.get('/api/v1/business', headers=headers(token_b))
        assert other_business.status_code == 200
        assert other_business.json()['description'] != 'PostgreSQL integration test'

        receptionist = client.put(
            '/api/v1/receptionist',
            headers=headers(token_a),
            json={'name': 'PostgreSQL Receptionist', 'language': 'English'},
        )
        assert receptionist.status_code == 200
        assert client.get(
            '/api/v1/receptionist',
            headers=headers(token_b),
        ).json()['name'] != 'PostgreSQL Receptionist'

        customer = client.post(
            '/api/v1/customers',
            headers=headers(token_a),
            json={'name': 'PostgreSQL Customer', 'email': f'customer-{run_id}@example.com'},
        )
        assert customer.status_code == 201
        customer_id = customer.json()['id']
        customer_update = client.put(
            f'/api/v1/customers/{customer_id}',
            headers=headers(token_a),
            json={'name': 'Updated PostgreSQL Customer'},
        )
        assert customer_update.status_code == 200
        assert customer_update.json()['name'] == 'Updated PostgreSQL Customer'
        assert client.get(
            f'/api/v1/customers/{customer_id}',
            headers=headers(token_b),
        ).status_code == 404

        starts_at = datetime.now(timezone.utc) + timedelta(days=30)
        appointment = client.post(
            '/api/v1/appointments',
            headers=headers(token_a),
            json={
                'customer_id': customer_id,
                'service': 'PostgreSQL appointment',
                'starts_at': starts_at.isoformat(),
                'ends_at': (starts_at + timedelta(minutes=45)).isoformat(),
            },
        )
        assert appointment.status_code == 201, appointment.text
        appointment_id = appointment.json()['id']
        appointment_update = client.put(
            f'/api/v1/appointments/{appointment_id}',
            headers=headers(token_a),
            json={'service': 'Updated PostgreSQL appointment'},
        )
        assert appointment_update.status_code == 200
        assert appointment_update.json()['service'] == 'Updated PostgreSQL appointment'
        assert client.get(
            f'/api/v1/appointments/{appointment_id}',
            headers=headers(token_b),
        ).status_code == 404

        faq = client.post(
            '/api/v1/knowledge/faqs',
            headers=headers(token_a),
            json={'question': 'PostgreSQL test question?', 'answer': 'Original answer'},
        )
        assert faq.status_code == 201
        faq_id = faq.json()['id']
        faq_update = client.put(
            f'/api/v1/knowledge/faqs/{faq_id}',
            headers=headers(token_a),
            json={'answer': 'Updated answer'},
        )
        assert faq_update.status_code == 200
        assert faq_update.json()['answer'] == 'Updated answer'
        voice_session = client.post('/api/v1/voice/sessions', headers=headers(token_a))
        assert voice_session.status_code == 201, voice_session.text
        voice_session_id = voice_session.json()['id']
        assert client.get(
            f'/api/v1/voice/sessions/{voice_session_id}',
            headers=headers(token_b),
        ).status_code == 404
        voice_turn = client.post(
            f'/api/v1/voice/sessions/{voice_session_id}/messages',
            headers=headers(token_a),
            json={'content': 'PostgreSQL test question?'},
        )
        assert voice_turn.status_code == 200, voice_turn.text
        assert voice_turn.json()['assistant_message']['content'] == 'Updated answer'
        voice_end = client.post(
            f'/api/v1/voice/sessions/{voice_session_id}/end',
            headers=headers(token_a),
        )
        assert voice_end.status_code == 200
        assert voice_end.json()['status'] == 'ended'
        handoff = client.post(
            '/api/v1/handoffs',
            headers=headers(token_a),
            json={
                'subject': 'PostgreSQL handoff',
                'reason': 'Integration tenant-isolation check',
                'priority': 'high',
                'customer_id': customer_id,
            },
        )
        assert handoff.status_code == 201
        handoff_id = handoff.json()['id']
        assert client.get(
            f'/api/v1/handoffs/{handoff_id}',
            headers=headers(token_b),
        ).status_code == 404
        assert len(client.get('/api/v1/handoffs/notifications', headers=headers(token_a)).json()) >= 1
        usage = client.get('/api/v1/usage/current', headers=headers(token_a))
        assert usage.status_code == 200
        assert usage.json()['plan'] == 'free'
        analytics = client.get('/api/v1/analytics/summary', headers=headers(token_a))
        assert analytics.status_code == 200
        assert analytics.json()['human_handoffs'] >= 1
        assert client.get(
            f'/api/v1/knowledge/faqs/{faq_id}',
            headers=headers(token_b),
        ).status_code == 404
        assert client.delete(
            f'/api/v1/knowledge/faqs/{faq_id}',
            headers=headers(token_a),
        ).status_code == 204
        assert client.delete(
            f'/api/v1/appointments/{appointment_id}',
            headers=headers(token_a),
        ).status_code == 204
        assert client.delete(
            f'/api/v1/customers/{customer_id}',
            headers=headers(token_a),
        ).status_code == 204
        assert client.get('/api/v1/customers', headers=headers(token_b)).json() == []
        assert client.get('/api/v1/appointments', headers=headers(token_b)).json() == []
        assert client.get('/api/v1/knowledge/faqs', headers=headers(token_b)).json() == []

        persisted_customer = client.post(
            '/api/v1/customers',
            headers=headers(token_a),
            json={'name': 'Persisted PostgreSQL Customer'},
        )
        assert persisted_customer.status_code == 201
        persisted_customer_id = persisted_customer.json()['id']

        client.close()
        with TestClient(app) as restarted_client:
            relogin = restarted_client.post(
                '/api/v1/auth/login',
                json={'email': owner_a_email, 'password': password},
            )
            assert relogin.status_code == 200
            restarted_token = relogin.json()['access_token']
            assert restarted_client.get(
                '/api/v1/business',
                headers=headers(restarted_token),
            ).json()['description'] == 'PostgreSQL integration test'
            rows = restarted_client.get(
                '/api/v1/customers',
                headers=headers(restarted_token),
            ).json()
            assert any(row['id'] == persisted_customer_id for row in rows)
            voice_history = restarted_client.get(
                '/api/v1/voice/sessions',
                headers=headers(restarted_token),
            )
            assert voice_history.status_code == 200
            assert any(row['id'] == voice_session_id for row in voice_history.json())
            persisted_voice = restarted_client.get(
                f'/api/v1/voice/sessions/{voice_session_id}',
                headers=headers(restarted_token),
            )
            assert persisted_voice.status_code == 200
            assert len(persisted_voice.json()['messages']) == 3

        assert password not in caplog.text
        assert owner_a['access_token'] not in caplog.text
    finally:
        with engine.begin() as connection:
            user_ids = list(connection.scalars(
                select(User.id).where(User.email.in_([owner_a_email, owner_b_email]))
            ))
            business_ids = list(connection.scalars(
                select(Business.id).where(Business.owner_user_id.in_(user_ids))
            )) if user_ids else []
            if business_ids:
                connection.execute(delete(Appointment).where(Appointment.business_id.in_(business_ids)))
                connection.execute(delete(FAQ).where(FAQ.business_id.in_(business_ids)))
                connection.execute(delete(Customer).where(Customer.business_id.in_(business_ids)))
                connection.execute(delete(ReceptionistSettings).where(
                    ReceptionistSettings.business_id.in_(business_ids)
                ))
                connection.execute(delete(Business).where(Business.id.in_(business_ids)))
            if user_ids:
                connection.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id.in_(user_ids)))
                connection.execute(delete(RefreshSession).where(RefreshSession.user_id.in_(user_ids)))
                connection.execute(delete(User).where(User.id.in_(user_ids)))
