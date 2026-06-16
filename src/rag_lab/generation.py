"""Answer generation over retrieved contexts (offline sim default, real when keyed).

``RAGAnswerGenerator.generate_answer`` keeps the original deterministic, offline
behavior (a grounded extractive answer with citation snippets) so existing tests and
golden outputs are unchanged. ``generate_answer_llm`` adds the real-when-keyed path,
mirroring ``llm-cost-latency-monitor``'s SDK: a ``mocked_response`` short-circuits to a
deterministic simulated answer; otherwise the real provider runs via
``shared_core.llm.LLMClientFactory`` with a graceful fallback to simulation when the SDK
is missing or no key is configured. Either way, latency + token + cost telemetry is
recorded into a shared ``LLMMetrics`` instance.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from shared_core.llmmetrics import LLMMetrics
from shared_core.pricing import calculate_cost


class RAGAnswerGenerator:
    """Builds grounded answers from retrieved contexts and records LLM telemetry."""

    def __init__(
        self,
        *,
        metrics: Optional[LLMMetrics] = None,
        api_keys: Optional[Dict[str, str]] = None,
        model: str = "gpt-4o-mini",
    ) -> None:
        self.metrics = metrics or LLMMetrics()
        self.api_keys = api_keys or {}
        self.model = model

    def generate_answer(
        self, query: str, retrieved_contexts: List[Dict]
    ) -> Dict[str, Any]:
        """Deterministic offline answer (unchanged behavior; the golden baseline)."""
        if not retrieved_contexts:
            return {"answer": "I do not have sufficient information.", "citations": []}

        combined_context = " ".join([c["content"] for c in retrieved_contexts])
        answer = f"Based on retrieved sources: {combined_context[:80]}..."
        return {
            "answer": answer,
            "citations": [c["content"][:30] for c in retrieved_contexts],
        }

    def generate_answer_llm(
        self,
        query: str,
        retrieved_contexts: List[Dict],
        *,
        mocked_response: Optional[str] = None,
        model: Optional[str] = None,
        prompt_version: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate an answer, recording latency/token/cost telemetry.

        ``mocked_response`` (or the absence of API keys) keeps this fully offline.
        Returns ``{answer, citations, telemetry}``.
        """
        model = model or self.model
        if not retrieved_contexts:
            base = {"answer": "I do not have sufficient information.", "citations": []}
            telemetry = self._record(query, base["answer"], model, prompt_version, 0.0)
            return {**base, "telemetry": telemetry}

        prompt = self._build_prompt(query, retrieved_contexts)
        start = time.perf_counter()
        error: Optional[str] = None

        if mocked_response is not None:
            text = mocked_response
        else:
            try:
                text = self._call_llm(model, prompt)
            except ImportError:
                text = self.generate_answer(query, retrieved_contexts)["answer"]
            except Exception as exc:  # noqa: BLE001 - record, don't crash caller
                error = f"{type(exc).__name__}: {exc}"
                text = self.generate_answer(query, retrieved_contexts)["answer"]

        latency_ms = (time.perf_counter() - start) * 1000.0
        telemetry = self._record(
            prompt, text, model, prompt_version, latency_ms, error=error
        )
        return {
            "answer": text,
            "citations": [c["content"][:30] for c in retrieved_contexts],
            "telemetry": telemetry,
        }

    def _build_prompt(self, query: str, contexts: List[Dict]) -> str:
        joined = "\n".join(f"[{i + 1}] {c['content']}" for i, c in enumerate(contexts))
        return (
            "Answer the question using only the context below. Cite sources as [n].\n\n"
            f"Context:\n{joined}\n\nQuestion: {query}\nAnswer:"
        )

    def _call_llm(self, model: str, prompt: str) -> str:
        """Invoke the real provider via shared_core. Raises on no SDK / no key."""
        import asyncio

        from shared_core.llm import LLMClientFactory

        openai_key = self.api_keys.get("openai")
        anthropic_key = self.api_keys.get("anthropic")
        is_anthropic = "claude" in model.lower()
        if is_anthropic and not anthropic_key:
            raise ImportError("No Anthropic API key configured")
        if not is_anthropic and not openai_key:
            raise ImportError("No OpenAI API key configured")

        factory = LLMClientFactory(
            openai_api_key=openai_key, anthropic_api_key=anthropic_key
        )
        if is_anthropic:
            response = asyncio.run(factory.generate_anthropic(model, prompt))
        else:
            response = asyncio.run(factory.generate_openai(model, prompt))
        return response.text

    def _record(
        self,
        prompt: str,
        text: str,
        model: str,
        prompt_version: Optional[str],
        latency_ms: float,
        *,
        error: Optional[str] = None,
    ) -> Dict[str, Any]:
        input_tokens = max(len(prompt) // 4, 0)
        output_tokens = max(len(text) // 4, 0)
        cost = calculate_cost(model, input_tokens, output_tokens)
        self.metrics.record(
            model=model,
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
            latency_ms=latency_ms,
            prompt_version=prompt_version,
            error=error,
            cost_usd=cost,
        )
        return {
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": cost,
            "latency_ms": latency_ms,
            "error": error,
        }
