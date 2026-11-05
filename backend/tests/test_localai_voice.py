import io
import json
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.services import localai_voice
from app.services.localai_voice import (
    LocalAIClient,
    LocalAILanguageModelProvider,
    LocalAISpeechToTextProvider,
    LocalAITextToSpeechProvider,
)
from app.services.voice_providers import VoiceProviderUnavailable


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


class CapturingClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post_json(self, path, payload):
        self.calls.append((path, payload))
        return self.response

    def post_multipart(self, path, fields, file_name, audio, content_type):
        self.calls.append((path, fields, file_name, audio, content_type))
        return self.response

    def post_audio(self, path, payload):
        self.calls.append((path, payload))
        return self.response


def test_localai_transcription_uses_language_and_rejects_bad_audio():
    client = CapturingClient({'text': 'नमस्ते'})
    provider = LocalAISpeechToTextProvider(client, 'whisper-multi', 'hi', 1024)

    assert provider.transcribe(b'fake-audio', 'audio/webm;codecs=opus') == 'नमस्ते'
    assert client.calls == [
        ('/v1/audio/transcriptions', {'model': 'whisper-multi', 'language': 'hi'},
         'audio.webm', b'fake-audio', 'audio/webm')
    ]
    with pytest.raises(ValueError, match='Unsupported audio format'):
        provider.transcribe(b'fake-audio', 'application/octet-stream')
    with pytest.raises(ValueError, match='size limit'):
        provider.transcribe(b'x' * 1025, 'audio/wav')
    assert len(client.calls) == 1


def test_localai_http_client_retries_timeout_and_sends_only_configured_auth(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request, timeout))
        if len(calls) == 1:
            raise TimeoutError
        return FakeResponse(b'{"text":"hello"}')

    monkeypatch.setattr(localai_voice, 'urlopen', fake_urlopen)
    monkeypatch.setattr(localai_voice.time, 'sleep', lambda _seconds: None)
    client = LocalAIClient('http://127.0.0.1:8080', 4, 1, 'test-local-key')

    assert client.post_json('/v1/test', {'message': 'hello'}) == {'text': 'hello'}
    assert len(calls) == 2
    request, timeout = calls[-1]
    assert request.full_url == 'http://127.0.0.1:8080/v1/test'
    assert request.get_header('Authorization') == 'Bearer test-local-key'
    assert timeout == 4


def test_localai_http_errors_do_not_expose_provider_response_or_key(monkeypatch):
    def fake_urlopen(request, timeout):
        raise HTTPError(request.full_url, 401, 'unauthorized', None, io.BytesIO(b'sensitive-error-body'))

    monkeypatch.setattr(localai_voice, 'urlopen', fake_urlopen)
    client = LocalAIClient('http://127.0.0.1:8080', 2, 0, 'secret-local-key')

    with pytest.raises(VoiceProviderUnavailable) as failure:
        client.post_json('/v1/test', {})
    assert 'sensitive-error-body' not in str(failure.value)
    assert 'secret-local-key' not in str(failure.value)


def test_localai_language_model_only_returns_verified_faq_text():
    faq = SimpleNamespace(id='faq-one', question='What are the opening hours?', answer='Weekdays, 9 to 5.')
    prompt = SimpleNamespace(
        business=SimpleNamespace(
            name='North Clinic',
            industry='Clinic',
            description=None,
            timezone='Asia/Kolkata',
            working_hours={'monday': {'open': '09:00', 'close': '17:00'}},
        ),
        receptionist=SimpleNamespace(
            name='Nora',
            language='Hindi',
            tone='Calm',
            instructions='Be concise.',
        ),
        faqs=[faq],
        workflow_state={'pending_booking': {'name': 'private caller'}, 'collecting_contact': False},
    )
    response = {
        'choices': [{
            'message': {
                'content': json.dumps({
                    'text': 'An invented model answer.',
                    'intent': 'faq',
                    'faq_id': 'faq-one',
                    'booking': None,
                    'contact': None,
                    'human_handoff': False,
                }),
            },
        }],
    }
    client = CapturingClient(response)
    provider = LocalAILanguageModelProvider(client, 'qwen-local')

    turn = provider.respond('When do you open?', prompt)

    assert turn.text == faq.answer
    assert turn.source_faq_id == 'faq-one'
    user_context = json.loads(client.calls[0][1]['messages'][1]['content'])
    assert user_context['business_context']['business_name'] == 'North Clinic'
    assert user_context['business_context']['faqs'][0]['id'] == 'faq-one'
    assert user_context['business_context']['workflow_state'] == {
        'pending_booking': True,
        'collecting_contact': False,
    }
    assert 'private caller' not in json.dumps(user_context)


def test_localai_language_model_rejects_unverified_faq_and_invalid_intents():
    faq = SimpleNamespace(id='faq-one', question='Hours?', answer='Weekdays.')
    prompt = SimpleNamespace(
        business=SimpleNamespace(name='Clinic', industry='Clinic', description=None, timezone='UTC', working_hours={}),
        receptionist=SimpleNamespace(name='Nora', language='English', tone='Calm', instructions=''),
        faqs=[faq],
        workflow_state={},
    )

    def response(intent, faq_id=None):
        return {
            'choices': [{
                'message': {
                    'content': json.dumps({
                        'text': 'Invented facts.',
                        'intent': intent,
                        'faq_id': faq_id,
                        'booking': None,
                        'contact': None,
                        'human_handoff': False,
                    }),
                },
            }],
        }

    unverified = LocalAILanguageModelProvider(
        CapturingClient(response('faq', 'other-business-faq')),
        'qwen-local',
    ).respond('Hours?', prompt)
    assert unverified.intent == 'clarify'
    assert 'Invented facts' not in unverified.text

    with pytest.raises(VoiceProviderUnavailable):
        LocalAILanguageModelProvider(
            CapturingClient(response(['confirm_booking'])),
            'qwen-local',
        ).respond('confirm', prompt)


def test_localai_tts_configures_model_and_voice():
    client = CapturingClient(b'RIFF-audio')
    provider = LocalAITextToSpeechProvider(client, 'piper-en', 'narrator')

    assert provider.synthesize('Welcome.') == b'RIFF-audio'
    assert client.calls == [(
        '/v1/audio/speech',
        {
            'model': 'piper-en',
            'input': 'Welcome.',
            'response_format': 'wav',
            'speed': 1.0,
            'voice': 'narrator',
        },
    )]


def test_localai_configuration_is_opt_in_and_requires_models_and_secure_production():
    mock_defaults = Settings(app_env='development', _env_file=None)
    assert mock_defaults.voice_llm_provider == 'mock'
    assert mock_defaults.voice_stt_provider == 'mock'
    assert mock_defaults.voice_tts_provider == 'mock'
    assert 'localai_api_key' not in repr(
        Settings(
            app_env='development',
            localai_api_key='never-display-this-local-key',
            _env_file=None,
        )
    )

    with pytest.raises(ValidationError, match='LOCALAI_LLM_MODEL'):
        Settings(app_env='development', voice_llm_provider='localai', _env_file=None)

    with pytest.raises(ValidationError, match='VOICE_LOCALAI_ENABLED'):
        Settings(
            app_env='development',
            voice_llm_provider='localai',
            localai_llm_model='qwen-local',
            _env_file=None,
        )

    with pytest.raises(ValidationError, match='local development hosts'):
        Settings(
            app_env='development',
            voice_llm_provider='localai',
            voice_localai_enabled=True,
            localai_llm_model='qwen-local',
            localai_base_url='http://ai-server.internal:8080',
            _env_file=None,
        )

    with pytest.raises(ValidationError, match='HTTPS'):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            frontend_origin='https://app.example.com',
            postgres_sslmode='verify-full',
            smtp_use_tls=True,
            postgres_password='a-strong-postgres-password',
            voice_llm_provider='localai',
            voice_localai_enabled=True,
            localai_llm_model='qwen-local',
            localai_base_url='http://127.0.0.1:8080',
            _env_file=None,
        )
