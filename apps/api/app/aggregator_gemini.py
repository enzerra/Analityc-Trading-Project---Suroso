"""Gemini selects chart evidence; the response cannot set ranks or statistics."""

import asyncio
import json
from time import monotonic
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, Field

from app.aggregator_engine import Candle, Fact, Recommendation


class Selection(BaseModel, extra="forbid"):
    method_id: str
    evidence_ids: list[str] = Field(min_length=1, max_length=3)


class Selections(BaseModel, extra="forbid"):
    methods: list[Selection] = Field(min_length=1, max_length=3)


class Explanation(BaseModel):
    snapshot_id: UUID
    status: Literal["gemini", "not_configured", "rate_limited", "unavailable", "empty"]
    evidence: dict[str, list[Fact]]
    retry_after_seconds: int | None = None


class Gemini:
    def __init__(self, client, key, model, *, clock=monotonic):
        self.client: httpx.AsyncClient = client
        self.key = key
        self.model = model
        self.clock = clock
        self.next_request = float("-inf")
        self.inflight: dict[UUID, asyncio.Task] = {}

    async def choose(
        self, bars: list[Candle], evidence: dict[str, list[Fact]]
    ) -> dict[str, list[Fact]]:
        payload = {
            "symbol": "SOL/USD",
            "timeframe": "1D UTC",
            "candles": [bar.model_dump(mode="json") for bar in bars],
            "evidence": {
                m: [fact.model_dump(mode="json") for fact in facts] for m, facts in evidence.items()
            },
        }
        response = await self.client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            headers={"x-goog-api-key": self.key},
            json={
                "systemInstruction": {
                    "parts": [
                        {
                            "text": (
                                "Read the public candles. Select one to three evidence IDs that best explain "
                                "each candidate. Include every method_id exactly once. "
                                "Rank evidence by relevance. Use only the provided IDs "
                                "for that method. Return JSON matching the schema."
                            )
                        }
                    ]
                },
                "contents": [{"parts": [{"text": json.dumps(payload, ensure_ascii=False)}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "responseJsonSchema": Selections.model_json_schema(),
                    "maxOutputTokens": 1024,
                },
            },
        )
        response.raise_for_status()
        candidate = response.json()["candidates"][0]
        if candidate.get("finishReason") != "STOP":
            raise ValueError("Incomplete Gemini response")
        output = "".join(
            part["text"] for part in candidate["content"]["parts"] if not part.get("thought")
        )
        selected = Selections.model_validate_json(output).methods
        if len(selected) != len(evidence) or {s.method_id for s in selected} != evidence.keys():
            raise ValueError("Gemini returned unknown or duplicate methods")
        result = {}
        for selection in selected:
            facts = {fact.id: fact for fact in evidence[selection.method_id]}
            if len(set(selection.evidence_ids)) != len(selection.evidence_ids):
                raise ValueError("Gemini returned duplicate evidence")
            result[selection.method_id] = [facts[i] for i in selection.evidence_ids]
        return {m: result[m] for m in evidence}

    async def explain(
        self, snapshot: UUID, bars: list[Candle], cards: list[Recommendation]
    ) -> Explanation:
        evidence = {card.method_id: card.evidence for card in cards}
        if not evidence or not self.key:
            return Explanation(
                snapshot_id=snapshot,
                evidence=evidence,
                status="not_configured" if evidence else "empty",
            )
        task = self.inflight.get(snapshot)
        remaining = self.next_request - self.clock()
        if task and task.done() and remaining <= 0 and task.result().status == "unavailable":
            task = None
        if task is None:
            if remaining > 0:
                return Explanation(
                    snapshot_id=snapshot,
                    evidence=evidence,
                    status="rate_limited",
                    retry_after_seconds=int(remaining) + 1,
                )
            self.next_request = self.clock() + 60
            task = asyncio.create_task(self.request(snapshot, bars, evidence))
            self.inflight[snapshot] = task
        return await asyncio.shield(task)

    async def request(self, snapshot, bars, evidence):
        status = "gemini"
        try:
            evidence = await self.choose(bars, evidence)
        except httpx.HTTPStatusError as exc:
            status = "unavailable"
            if exc.response.status_code == 429:
                retry = exc.response.headers.get("retry-after", "")
                if retry.isdigit():
                    self.next_request = max(self.next_request, self.clock() + int(retry))
        except (httpx.RequestError, ValueError, TypeError, KeyError, IndexError, AttributeError):
            status = "unavailable"
        return Explanation(snapshot_id=snapshot, evidence=evidence, status=status)
