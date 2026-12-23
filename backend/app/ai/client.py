"""Async OpenAI client wrapper with JSON-mode helpers and graceful degradation."""
from __future__ import annotations

import logging
from typing import Optional

from openai import AsyncOpenAI
from openai import APIError, APITimeoutError, RateLimitError

from app.config import settings

logger = logging.getLogger(__name__)


class AIClient:
    """Wrapper around the OpenAI Async client.

    When no API key is configured the client operates in a disabled state and chat calls return
    ``None`` so the pipeline can continue (producing graph/heuristic findings only) instead of
    crashing. This keeps local development possible without an OpenAI key.
    """

    def __init__(self) -> None:
        self._client: Optional[AsyncOpenAI] = None
        self.model = settings.openai_model
        if settings.has_openai:
            self._client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=90.0)

    @property
    def enabled(self) -> bool:
        return self._client is not None

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.1,
    ) -> Optional[str]:
        """Run a chat completion in JSON mode and return the raw content string.

        Returns ``None`` if the client is disabled or the call fails after handling.
        """
        if self._client is None:
            logger.info("AIClient disabled (no OPENAI_API_KEY); skipping completion.")
            return None
        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content
        except RateLimitError as exc:
            logger.warning("OpenAI rate limit: %s", exc)
        except APITimeoutError as exc:
            logger.warning("OpenAI timeout: %s", exc)
        except APIError as exc:
            logger.warning("OpenAI API error: %s", exc)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Unexpected OpenAI error: %s", exc)
        return None

    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.3,
    ) -> Optional[str]:
        """Run a chat completion returning free-form text (e.g. PR descriptions)."""
        if self._client is None:
            return None
        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("OpenAI text completion error: %s", exc)
            return None


ai_client = AIClient()
