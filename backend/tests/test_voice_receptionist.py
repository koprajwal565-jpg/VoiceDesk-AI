from datetime import datetime, timedelta, timezone

from app.services import voice_receptionist
from app.api.v1 import voice as voice_api
from app.services.voice_providers import AssistantTurn


def register_workspace(client, email: str, business_name: str) -> str:
    response = client.post(
        '/api/v1/auth/register',
        json={
            'full_name': 'Voice Test Owner',
            'email': email,
            'password': 'a-long-and-secure-passphrase',
            'business_name': business_name,
            'industry': 'Healthcare',
        },
    )
    assert response.status_code == 201, response.text
    return response.json()['access_token']


def test_voice_sessions_faq_tenant_isolation_handoff_and_termination(client):
    owner_a = register_workspace(client, 'voice-a@example.com', 'Voice Test A')
    owner_b = register_workspace(client, 'voice-b@example.com', 'Voice Test B')
    client.headers['Authorization'] = f'Bearer {owner_a}'
    faq = client.post(
        '/api/v1/knowledge/faqs',
        json={'question': 'What are your hours?', 'answer': 'We are open weekdays.'},
    )
    assert faq.status_code == 201

    created = client.post('/api/v1/voice/sessions')
    assert created.status_code == 201, created.text
    session = created.json()
    session_id = session['id']
    assert session['status'] == 'active'
    assert session['messages'][0]['role'] == 'assistant'
    assert 'Voice Test A' in session['messages'][0]['content']
    assert 'VoiceDesk' in session['messages'][0]['content']

    answer = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': 'What are your hours?'},
    )
    assert answer.status_code == 200
    assert answer.json()['assistant_message']['content'] == 'We are open weekdays.'

    handoff = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': 'I need to speak to a real person'},
    )
    assert handoff.status_code == 200
    assert handoff.json()['human_handoff'] is True
    client.headers['Authorization'] = f'Bearer {owner_b}'
    assert client.get(f'/api/v1/voice/sessions/{session_id}').status_code == 404
    assert client.get('/api/v1/voice/sessions').json() == []

    client.headers['Authorization'] = f'Bearer {owner_a}'
    history = client.get('/api/v1/voice/sessions')
    assert history.status_code == 200
    assert history.json()[0]['human_handoff'] is True
    ended = client.post(f'/api/v1/voice/sessions/{session_id}/end')
    assert ended.status_code == 200
    assert ended.json()['status'] == 'ended'
    assert ended.json()['ended_at'] is not None
    assert client.post(f'/api/v1/voice/sessions/{session_id}/start').status_code == 409


def test_voice_booking_requires_confirmation_and_rechecks_availability(client):
    token = register_workspace(client, 'voice-booking@example.com', 'Voice Booking Test')
    client.headers['Authorization'] = f'Bearer {token}'
    start = datetime.now(timezone.utc) + timedelta(days=2)
    start = start.replace(hour=10, minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    day = start.strftime('%A').lower()
    hours = {day: {'closed': False, 'open': '00:00', 'close': '23:59'}}
    updated = client.put(
        '/api/v1/business',
        json={'working_hours': hours, 'timezone': 'UTC'},
    )
    assert updated.status_code == 200, updated.text

    session = client.post('/api/v1/voice/sessions').json()
    session_id = session['id']
    request = (
        f'book: {start.isoformat()} | {end.isoformat()} | Consultation | '
        'Taylor Example | +1 555 555 1212'
    )
    proposed = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': request},
    )
    assert proposed.status_code == 200
    assert 'No appointment has been created yet' in proposed.json()['assistant_message']['content']
    assert client.get('/api/v1/appointments').json() == []

    confirmed = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': 'CONFIRM'},
    )
    assert confirmed.status_code == 200
    assert 'appointment is confirmed' in confirmed.json()['assistant_message']['content']
    appointments = client.get('/api/v1/appointments').json()
    assert len(appointments) == 1
    assert appointments[0]['customer_name'] == 'Taylor Example'


def test_voice_invalid_booking_and_provider_timeout_are_safe(client, monkeypatch):
    token = register_workspace(client, 'voice-errors@example.com', 'Voice Error Test')
    client.headers['Authorization'] = f'Bearer {token}'
    session = client.post('/api/v1/voice/sessions').json()
    session_id = session['id']

    invalid = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': 'book: tomorrow | later | Checkup | Taylor Example | 123'},
    )
    assert invalid.status_code == 200
    assert 'valid ISO' in invalid.json()['assistant_message']['content']
    assert client.get('/api/v1/appointments').json() == []

    class TimedOutProvider:
        def respond(self, _message, _prompt):
            raise TimeoutError

    monkeypatch.setattr(voice_receptionist, 'language_model_provider', TimedOutProvider())
    interrupted = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': 'Please help me'},
    )
    assert interrupted.status_code == 200
    assert interrupted.json()['status'] == 'interrupted'
    assert client.post(f'/api/v1/voice/sessions/{session_id}/start').json()['status'] == 'active'
    assert client.post(f'/api/v1/voice/sessions/{session_id}/end').json()['status'] == 'ended'


def test_language_model_cannot_confirm_without_explicit_current_confirmation(client, monkeypatch):
    token = register_workspace(client, 'voice-confirm-guard@example.com', 'Voice Confirm Guard')
    client.headers['Authorization'] = f'Bearer {token}'
    start = datetime.now(timezone.utc) + timedelta(days=2)
    start = start.replace(hour=10, minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    day = start.strftime('%A').lower()
    updated = client.put(
        '/api/v1/business',
        json={
            'working_hours': {day: {'closed': False, 'open': '00:00', 'close': '23:59'}},
            'timezone': 'UTC',
        },
    )
    assert updated.status_code == 200
    session_id = client.post('/api/v1/voice/sessions').json()['id']
    request = (
        f'book: {start.isoformat()} | {end.isoformat()} | Consultation | '
        'Taylor Example | +1 555 555 1212'
    )
    proposed = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': request},
    )
    assert proposed.status_code == 200

    class HallucinatedConfirmation:
        def respond(self, _message, _prompt):
            return AssistantTurn('The appointment is booked.', intent='confirm_booking')

    monkeypatch.setattr(voice_receptionist, 'language_model_provider', HallucinatedConfirmation())
    response = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': 'Maybe later'},
    )
    assert response.status_code == 200
    assert response.json()['assistant_message']['content'] != 'The appointment is booked.'
    assert client.get('/api/v1/appointments').json() == []


def test_voice_message_rejects_whitespace_only_input(client):
    token = register_workspace(client, 'voice-blank@example.com', 'Voice Blank Test')
    client.headers['Authorization'] = f'Bearer {token}'
    session_id = client.post('/api/v1/voice/sessions').json()['id']

    response = client.post(
        f'/api/v1/voice/sessions/{session_id}/messages',
        json={'content': '   '},
    )
    assert response.status_code == 422


def test_audio_turn_persists_transcript_and_reports_speech_availability(client, monkeypatch):
    token = register_workspace(client, 'voice-audio@example.com', 'Voice Audio Test')
    client.headers['Authorization'] = f'Bearer {token}'
    session_id = client.post('/api/v1/voice/sessions').json()['id']

    class SpeechToText:
        def transcribe(self, audio, content_type):
            assert audio == b'audio-bytes'
            assert content_type == 'audio/webm'
            return 'What are your hours?'

    class TextToSpeech:
        def synthesize(self, text):
            assert text
            return b'RIFF-audio'

    monkeypatch.setattr(voice_api, 'speech_to_text_provider', SpeechToText())
    monkeypatch.setattr(voice_api, 'text_to_speech_provider', TextToSpeech())
    response = client.post(
        f'/api/v1/voice/sessions/{session_id}/audio',
        files={'audio': ('sample.webm', b'audio-bytes', 'audio/webm')},
    )
    assert response.status_code == 200
    assert response.json()['transcript'] == 'What are your hours?'
    assert response.json()['speech_available'] is True
    assert response.json()['audio_content_type'] == 'audio/wav'
    assert response.json()['audio_base64']
    assert len(client.get(f'/api/v1/voice/sessions/{session_id}').json()['messages']) == 3
