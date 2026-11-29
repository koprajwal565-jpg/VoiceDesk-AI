from datetime import datetime, timedelta

from app.core.config import settings


def register_workspace(client, email: str, business_name: str) -> str:
    response = client.post(
        '/api/v1/auth/register',
        json={
            'full_name': 'Workspace Owner',
            'email': email,
            'password': 'a-long-and-secure-passphrase',
            'business_name': business_name,
            'industry': 'Healthcare',
        },
    )
    assert response.status_code == 201
    return response.json()['access_token']


def auth(client, token: str) -> None:
    client.headers['Authorization'] = f'Bearer {token}'


def create_customer(client, name: str = 'Alex Morgan') -> dict:
    response = client.post(
        '/api/v1/customers',
        json={
            'name': name,
            'phone': '+1 555 0100',
            'email': f'{name.casefold().replace(" ", ".")}@example.com',
            'notes': 'Prefers morning appointments',
        },
    )
    assert response.status_code == 201
    return response.json()


def create_appointment(client, customer_id: str, starts_at: str = '2026-11-05T09:00:00+00:00') -> dict:
    ends_at = (datetime.fromisoformat(starts_at) + timedelta(hours=1)).isoformat()
    response = client.post(
        '/api/v1/appointments',
        json={
            'customer_id': customer_id,
            'service': 'Initial consultation',
            'starts_at': starts_at,
            'ends_at': ends_at,
            'status': 'confirmed',
            'notes': 'Bring intake form',
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_business_settings_and_receptionist_persist(client):
    token = register_workspace(client, 'settings@example.com', 'Northside Health')
    auth(client, token)

    updated = client.put(
        '/api/v1/business',
        json={
            'name': 'Northside Health Center',
            'industry': 'Primary care',
            'description': 'Community health clinic',
            'contact_phone': '+1 555 0101',
            'contact_email': 'frontdesk@example.com',
            'address': '12 Main Street',
            'timezone': 'America/Chicago',
            'working_hours': {
                'monday': {'closed': False, 'open': '09:00', 'close': '17:00'},
                'sunday': {'closed': True},
            },
        },
    )
    assert updated.status_code == 200
    assert updated.json()['name'] == 'Northside Health Center'
    assert updated.json()['working_hours']['monday']['open'].startswith('09:00')
    assert client.get('/api/v1/business').json()['contact_email'] == 'frontdesk@example.com'

    settings = client.get('/api/v1/receptionist')
    assert settings.status_code == 200
    receptionist_id = settings.json()['id']
    saved = client.put(
        '/api/v1/receptionist',
        json={
            'name': 'Nora',
            'greeting_message': 'Welcome to Northside. How can I help?',
            'language': 'English',
            'tone': 'Calm and professional',
            'instructions': 'Confirm the caller needs before collecting details.',
            'is_available': True,
        },
    )
    assert saved.status_code == 200
    assert saved.json()['name'] == 'Nora'
    assert saved.json()['is_available'] is True
    assert client.get('/api/v1/receptionist').json()['id'] == receptionist_id


def test_customer_crud_search_and_appointment_reference(client):
    token = register_workspace(client, 'customers@example.com', 'Customer Clinic')
    auth(client, token)
    customer = create_customer(client)
    customer_id = customer['id']

    listed = client.get('/api/v1/customers?q=Alex')
    assert listed.status_code == 200
    assert [row['id'] for row in listed.json()] == [customer_id]
    changed = client.put(
        f'/api/v1/customers/{customer_id}',
        json={'name': 'Alex Morgan-Smith', 'phone': '+1 555 0200'},
    )
    assert changed.status_code == 200
    assert changed.json()['name'] == 'Alex Morgan-Smith'

    appointment = create_appointment(client, customer_id)
    blocked = client.delete(f'/api/v1/customers/{customer_id}')
    assert blocked.status_code == 409
    assert client.delete(f"/api/v1/appointments/{appointment['id']}").status_code == 204
    assert client.delete(f'/api/v1/customers/{customer_id}').status_code == 204
    assert client.get(f'/api/v1/customers/{customer_id}').status_code == 404


def test_appointment_crud_search_overlap_and_cancel(client):
    token = register_workspace(client, 'appointments@example.com', 'Appointment Clinic')
    auth(client, token)
    customer = create_customer(client)
    appointment = create_appointment(client, customer['id'])
    appointment_id = appointment['id']
    assert appointment['customer_name'] == customer['name']

    overlapping = client.post(
        '/api/v1/appointments',
        json={
            'customer_id': customer['id'],
            'service': 'Follow-up',
            'starts_at': '2026-11-05T09:30:00+00:00',
            'ends_at': '2026-11-05T10:30:00+00:00',
        },
    )
    assert overlapping.status_code == 409

    updated = client.put(
        f'/api/v1/appointments/{appointment_id}',
        json={
            'service': 'Follow-up consultation',
            'starts_at': '2026-11-05T11:00:00+00:00',
            'ends_at': '2026-11-05T12:00:00+00:00',
            'status': 'rescheduled',
        },
    )
    assert updated.status_code == 200
    assert updated.json()['service'] == 'Follow-up consultation'
    assert updated.json()['status'] == 'rescheduled'
    assert client.get('/api/v1/appointments?q=Follow-up').json()[0]['id'] == appointment_id
    assert client.get('/api/v1/appointments?status=unknown').status_code == 422

    cancelled = client.post(
        f'/api/v1/appointments/{appointment_id}/cancel',
        json={
            'customer_id': customer['id'],
            'customer_phone': customer['phone'],
            'confirmation': True,
            'idempotency_key': 'cancel-appointment-test-1',
        },
    )
    assert cancelled.status_code == 200
    assert cancelled.json()['status'] == 'cancelled'
    assert client.post(
        f'/api/v1/appointments/{appointment_id}/cancel',
        json={
            'customer_id': customer['id'],
            'customer_phone': customer['phone'],
            'confirmation': True,
            'idempotency_key': 'cancel-appointment-test-1',
        },
    ).json()['status'] == 'cancelled'
    assert len(client.get(f'/api/v1/appointments/{appointment_id}/audit').json()) == 1
    assert client.get(f'/api/v1/appointments/{appointment_id}').status_code == 200
    assert client.delete(f'/api/v1/appointments/{appointment_id}').status_code == 204


def test_faq_crud_and_search(client):
    token = register_workspace(client, 'faqs@example.com', 'FAQ Clinic')
    auth(client, token)
    created = client.post(
        '/api/v1/knowledge/faqs',
        json={'question': 'When are you open?', 'answer': 'Monday to Friday, 9 AM to 5 PM.'},
    )
    assert created.status_code == 201
    faq_id = created.json()['id']
    assert client.get('/api/v1/knowledge/faqs?q=Friday').json()[0]['id'] == faq_id
    updated = client.put(
        f'/api/v1/knowledge/faqs/{faq_id}',
        json={'answer': 'Weekdays, 8 AM to 4 PM.'},
    )
    assert updated.status_code == 200
    assert updated.json()['answer'].startswith('Weekdays')
    assert client.delete(f'/api/v1/knowledge/faqs/{faq_id}').status_code == 204
    assert client.get('/api/v1/knowledge/faqs').json() == []


def test_guarded_reschedule_verifies_identity_availability_and_audit(client):
    token = register_workspace(client, 'reschedule@example.com', 'Reschedule Clinic')
    auth(client, token)
    assert client.put(
        '/api/v1/business',
        json={
            'timezone': 'UTC',
            'working_hours': {
                'monday': {'closed': False, 'open': '08:00', 'close': '18:00'},
                'tuesday': {'closed': False, 'open': '08:00', 'close': '18:00'},
            },
        },
    ).status_code == 200
    customer = create_customer(client)
    appointment = create_appointment(client, customer['id'], '2027-01-04T09:00:00+00:00')
    request = {
        'customer_id': customer['id'],
        'customer_phone': customer['phone'],
        'confirmation': True,
        'idempotency_key': 'reschedule-appointment-test-1',
        'starts_at': '2027-01-04T11:00:00+00:00',
        'ends_at': '2027-01-04T12:00:00+00:00',
    }
    changed = client.post(f"/api/v1/appointments/{appointment['id']}/reschedule", json=request)
    assert changed.status_code == 200
    assert changed.json()['status'] == 'rescheduled'
    assert client.post(f"/api/v1/appointments/{appointment['id']}/reschedule", json=request).json()['status'] == 'rescheduled'
    wrong_identity = {**request, 'idempotency_key': 'reschedule-appointment-test-2', 'customer_phone': '+1 555 9999'}
    assert client.post(f"/api/v1/appointments/{appointment['id']}/reschedule", json=wrong_identity).status_code == 403
    conflicting = create_appointment(client, customer['id'], '2027-01-04T13:00:00+00:00')
    conflict_request = {
        **request,
        'idempotency_key': 'reschedule-appointment-test-3',
        'starts_at': '2027-01-04T13:30:00+00:00',
        'ends_at': '2027-01-04T14:30:00+00:00',
    }
    assert client.post(f"/api/v1/appointments/{appointment['id']}/reschedule", json=conflict_request).status_code == 409
    assert client.get(f"/api/v1/appointments/{conflicting['id']}/audit").json() == []


def test_handoff_workflow_is_tenant_scoped_and_audited(client):
    token = register_workspace(client, 'handoff@example.com', 'Handoff Clinic')
    auth(client, token)
    customer = create_customer(client)
    staff = client.post(
        '/api/v1/handoffs/staff',
        json={'name': 'Front Desk', 'email': 'frontdesk@example.com', 'role': 'coordinator'},
    )
    assert staff.status_code == 201
    staff_id = staff.json()['id']
    handoff = client.post(
        '/api/v1/handoffs',
        json={
            'subject': 'Caller needs a specialist',
            'reason': 'The caller asked for a staff member.',
            'priority': 'high',
            'customer_id': customer['id'],
        },
    )
    assert handoff.status_code == 201
    handoff_id = handoff.json()['id']
    assert handoff.json()['status'] == 'pending'
    notifications = client.get('/api/v1/handoffs/notifications')
    assert notifications.status_code == 200
    assert len(notifications.json()) == 1
    read = client.patch(f"/api/v1/handoffs/notifications/{notifications.json()[0]['id']}/read")
    assert read.status_code == 200
    assert read.json()['read_at'] is not None
    assigned = client.patch(
        f'/api/v1/handoffs/{handoff_id}',
        json={'assigned_staff_id': staff_id, 'status': 'in_progress'},
    )
    assert assigned.status_code == 200
    assert assigned.json()['status'] == 'in_progress'
    unassigned = client.patch(
        f'/api/v1/handoffs/{handoff_id}',
        json={'assigned_staff_id': None},
    )
    assert unassigned.status_code == 200
    assert unassigned.json()['assigned_staff_id'] is None
    history = client.get(f'/api/v1/handoffs/{handoff_id}/history')
    assert history.status_code == 200
    assert [event['event_type'] for event in history.json()] == [
        'created', 'assigned', 'status_changed', 'unassigned',
    ]
    rejected = client.patch(
        f'/api/v1/handoffs/{handoff_id}',
        json={'status': 'rejected'},
    )
    assert rejected.status_code == 200
    assert rejected.json()['status'] == 'rejected'

    second_token = register_workspace(client, 'handoff-other@example.com', 'Other Clinic')
    auth(client, second_token)
    assert client.get(f'/api/v1/handoffs/{handoff_id}').status_code == 404
    assert client.patch(f'/api/v1/handoffs/{handoff_id}', json={'status': 'closed'}).status_code == 404
    assert client.get('/api/v1/handoffs').json() == []


def test_usage_snapshot_and_limit_enforcement(client, monkeypatch):
    token = register_workspace(client, 'usage@example.com', 'Usage Clinic')
    auth(client, token)
    snapshot = client.get('/api/v1/usage/current')
    assert snapshot.status_code == 200
    assert snapshot.json()['plan'] == 'free'
    assert snapshot.json()['remaining']['ai_requests'] > 0

    monkeypatch.setitem(settings.__dict__, 'usage_plan_limits', {
        'free': {'ai_requests': 0, 'tokens': 0, 'audio_seconds': 0, 'stt_seconds': 0, 'tts_seconds': 0},
        'starter': {'ai_requests': 1000, 'tokens': 1000000, 'audio_seconds': 6000, 'stt_seconds': 6000, 'tts_seconds': 6000},
        'professional': {'ai_requests': 5000, 'tokens': 5000000, 'audio_seconds': 30000, 'stt_seconds': 30000, 'tts_seconds': 30000},
        'business': {'ai_requests': 20000, 'tokens': 20000000, 'audio_seconds': 120000, 'stt_seconds': 120000, 'tts_seconds': 120000},
    })
    session = client.post('/api/v1/voice/sessions')
    assert session.status_code == 201
    blocked = client.post(
        f"/api/v1/voice/sessions/{session.json()['id']}/messages",
        json={'content': 'What are your office hours?'},
    )
    assert blocked.status_code == 429
    assert 'limit reached' in blocked.json()['detail'].lower()


def test_business_resource_validation_rejects_empty_required_values(client):
    token = register_workspace(client, 'validation@example.com', 'Validation Clinic')
    auth(client, token)

    assert client.put('/api/v1/business', json={'name': '  '}).status_code == 422
    assert client.put('/api/v1/business', json={'timezone': None}).status_code == 422
    assert client.put('/api/v1/business', json={'working_hours': None}).status_code == 422
    assert client.put('/api/v1/receptionist', json={'name': '  '}).status_code == 422
    assert client.put('/api/v1/receptionist', json={'instructions': None}).status_code == 422
    assert client.put('/api/v1/receptionist', json={'is_available': None}).status_code == 422
    assert client.post('/api/v1/customers', json={'name': '  '}).status_code == 422
    assert client.post(
        '/api/v1/knowledge/faqs',
        json={'question': '   ', 'answer': 'An answer'},
    ).status_code == 422
    customer = create_customer(client)
    assert client.put(
        f"/api/v1/customers/{customer['id']}",
        json={'name': None},
    ).status_code == 422


def test_customer_contact_filters_and_pagination(client):
    token = register_workspace(client, 'customer-filters@example.com', 'Filter Clinic')
    auth(client, token)
    with_email = client.post(
        '/api/v1/customers',
        json={'name': 'Email Customer', 'email': 'email@example.com'},
    )
    without_email = client.post(
        '/api/v1/customers',
        json={'name': 'Phone Customer', 'phone': '+1 555 0110'},
    )
    assert with_email.status_code == 201
    assert without_email.status_code == 201
    assert [row['name'] for row in client.get('/api/v1/customers?has_email=true').json()] == ['Email Customer']
    assert [row['name'] for row in client.get('/api/v1/customers?has_phone=true').json()] == ['Phone Customer']
    assert client.get('/api/v1/customers?limit=1&offset=0').status_code == 200
    assert client.get('/api/v1/customers?limit=101').status_code == 422

def test_tenant_isolation_for_all_business_resources(client):
    first_token = register_workspace(client, 'owner-a@example.com', 'Business A')
    auth(client, first_token)
    customer = create_customer(client, 'Taylor A')
    appointment = create_appointment(client, customer['id'])
    faq = client.post(
        '/api/v1/knowledge/faqs',
        json={'question': 'Business A question?', 'answer': 'Business A answer.'},
    ).json()

    second_token = register_workspace(client, 'owner-b@example.com', 'Business B')
    auth(client, second_token)
    assert client.get('/api/v1/business').json()['name'] == 'Business B'
    assert client.put('/api/v1/business', json={'name': 'Attacked Business'}).status_code == 200
    assert client.get('/api/v1/business').json()['name'] == 'Attacked Business'
    assert client.get('/api/v1/receptionist').status_code == 200
    assert client.put('/api/v1/receptionist', json={'name': 'Intruder'}).status_code == 200
    assert client.get(f"/api/v1/customers/{customer['id']}").status_code == 404
    assert client.put(f"/api/v1/customers/{customer['id']}", json={'name': 'Changed Name'}).status_code == 404
    assert client.delete(f"/api/v1/customers/{customer['id']}").status_code == 404
    assert client.get(f"/api/v1/appointments/{appointment['id']}").status_code == 404
    assert client.put(f"/api/v1/appointments/{appointment['id']}", json={'notes': 'intrude'}).status_code == 404
    assert client.post(f"/api/v1/appointments/{appointment['id']}/cancel").status_code == 404
    assert client.get(f"/api/v1/knowledge/faqs/{faq['id']}").status_code == 404
    assert client.put(f"/api/v1/knowledge/faqs/{faq['id']}", json={'answer': 'Changed'}).status_code == 404
    assert client.delete(f"/api/v1/knowledge/faqs/{faq['id']}").status_code == 404
    assert client.get('/api/v1/customers').json() == []
    assert client.get('/api/v1/appointments').json() == []
    assert client.get('/api/v1/knowledge/faqs').json() == []
    auth(client, first_token)
    assert client.get('/api/v1/business').json()['name'] == 'Business A'
    assert client.get('/api/v1/receptionist').json()['name'] != 'Intruder'


def test_validation_rejects_bad_business_hours_and_naive_appointment_times(client):
    token = register_workspace(client, 'validation@example.com', 'Validation Clinic')
    auth(client, token)
    bad_timezone = client.put('/api/v1/business', json={'timezone': 'Not/A_Timezone'})
    assert bad_timezone.status_code == 422
    bad_hours = client.put(
        '/api/v1/business',
        json={'working_hours': {'monday': {'closed': False, 'open': '17:00', 'close': '09:00'}}},
    )
    assert bad_hours.status_code == 422
    customer = create_customer(client)
    naive_time = client.post(
        '/api/v1/appointments',
        json={
            'customer_id': customer['id'],
            'service': 'Consultation',
            'starts_at': '2026-11-05T09:00:00',
            'ends_at': '2026-11-05T10:00:00',
        },
    )
    assert naive_time.status_code == 422


def test_business_endpoints_require_authentication(client):
    for path in [
        '/api/v1/business',
        '/api/v1/receptionist',
        '/api/v1/customers',
        '/api/v1/appointments',
        '/api/v1/knowledge/faqs',
    ]:
        assert client.get(path).status_code == 401
