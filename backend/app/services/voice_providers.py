from dataclasses import dataclass
from typing import Protocol

from app.models import Business, FAQ, ReceptionistSettings


class VoiceProviderUnavailable(Exception):
    pass


@dataclass(frozen=True)
class VoicePrompt:
    business: Business
    receptionist: ReceptionistSettings
    faqs: list[FAQ]
    workflow_state: dict


@dataclass(frozen=True)
class AssistantTurn:
    text: str
    intent: str = 'answer'
    booking: dict | None = None
    contact: dict | None = None
    human_handoff: bool = False
    source_faq_id: str | None = None


class SpeechToTextProvider(Protocol):
    def transcribe(self, audio: bytes, content_type: str) -> str: ...


class LanguageModelProvider(Protocol):
    def respond(self, message: str, prompt: VoicePrompt) -> AssistantTurn: ...


class TextToSpeechProvider(Protocol):
    def synthesize(
        self,
        text: str,
        voice: str | None = None,
        speed: float = 1.0,
        response_format: str = 'wav',
    ) -> bytes: ...


class RealtimeSessionManager(Protocol):
    def start(self, session_id: str) -> None: ...

    def stop(self, session_id: str) -> None: ...


class MockSpeechToTextProvider:
    def transcribe(self, audio: bytes, content_type: str) -> str:
        raise VoiceProviderUnavailable('Speech recognition is not configured.')


class MockTextToSpeechProvider:
    def synthesize(
        self,
        text: str,
        voice: str | None = None,
        speed: float = 1.0,
        response_format: str = 'wav',
    ) -> bytes:
        raise VoiceProviderUnavailable('Speech synthesis is not configured.')


class MockRealtimeSessionManager:
    def start(self, session_id: str) -> None:
        return None

    def stop(self, session_id: str) -> None:
        return None


class MockLanguageModelProvider:
    """Deterministic local responder; no external model or provider keys are used."""

    def respond(self, message: str, prompt: VoicePrompt) -> AssistantTurn:
        text = message.strip()
        lowered = text.casefold()
        state = prompt.workflow_state

        if state.get('pending_booking') and lowered in {'confirm', 'confirm booking', 'yes, book it'}:
            return AssistantTurn(
                'I will check and submit the booking now.',
                intent='confirm_booking',
            )
        if any(term in lowered for term in ('cancel appointment', 'cancel my', 'reschedule')):
            return AssistantTurn(
                'I cannot verify or change appointments in this mock receptionist. I can hand this request to the business team.',
                intent='handoff',
                human_handoff=True,
            )
        if any(term in lowered for term in ('human', 'real person', 'staff member', 'speak to someone')):
            return AssistantTurn(
                'I can pass this conversation to the business team for follow-up.',
                intent='handoff',
                human_handoff=True,
            )

        if lowered.startswith('book:'):
            parts = [part.strip() for part in text[5:].split('|')]
            if len(parts) != 5:
                return AssistantTurn(
                    'To check a booking request, provide: book: start ISO date/time | end ISO date/time | service | your name | phone number.',
                    intent='collect_booking',
                )
            return AssistantTurn(
                'I will check the requested time before asking you to confirm.',
                intent='check_booking',
                booking={
                    'starts_at': parts[0],
                    'ends_at': parts[1],
                    'service': parts[2],
                    'name': parts[3],
                    'phone': parts[4],
                },
            )

        if state.get('collecting_contact'):
            parts = [part.strip() for part in text.split('|', maxsplit=2)]
            if len(parts) != 3 or not all(parts):
                return AssistantTurn(
                    'Please provide your name, phone number, and reason for the follow-up, separated by |.',
                    intent='collect_contact',
                )
            return AssistantTurn(
                'Thank you. I have saved your contact request for the business team.',
                intent='save_contact',
                contact={'name': parts[0], 'phone': parts[1], 'purpose': parts[2]},
            )
        if any(term in lowered for term in ('call me', 'contact me', 'leave a message', 'call back', 'callback')):
            return AssistantTurn(
                'I can ask the business team to follow up. Please provide your name, phone number, and reason, separated by |.',
                intent='collect_contact',
            )

        if any(term in lowered for term in ('book an appointment', 'schedule an appointment', 'make an appointment')):
            return AssistantTurn(
                'Please provide the exact start and end date/time with timezone, service, your name, and phone in this format: book: start ISO date/time | end ISO date/time | service | name | phone.',
                intent='collect_booking',
            )

        faq = self._find_faq(text, prompt.faqs)
        if faq:
            return AssistantTurn(faq.answer, intent='faq', source_faq_id=str(faq.id))
        return AssistantTurn(
            f'I do not have a verified answer in {prompt.business.name}’s saved information. '
            'Could you share more detail, or would you like me to pass this to the business team?',
            intent='clarify',
        )

    @staticmethod
    def _find_faq(message: str, faqs: list[FAQ]) -> FAQ | None:
        words = {word for word in ''.join(char.lower() if char.isalnum() else ' ' for char in message).split()
                 if len(word) > 2}
        if not words:
            return None
        ranked: list[tuple[float, FAQ]] = []
        for faq in faqs:
            question_words = {
                word for word in ''.join(char.lower() if char.isalnum() else ' ' for char in faq.question).split()
                if len(word) > 2
            }
            if question_words:
                overlap = len(words & question_words)
                ranked.append((overlap / len(question_words), faq))
        if not ranked:
            return None
        score, faq = max(ranked, key=lambda item: item[0])
        return faq if score >= 0.6 else None
