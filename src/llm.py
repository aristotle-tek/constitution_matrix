from __future__ import annotations

import json
import os
import re
import sys
import time
from typing import Any

import requests


def load_dotenv_if_available(path: str = ".env") -> None:
    """Small local dotenv loader to keep this project self-contained."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def sentence_snippet(text: str, limit: int = 220) -> str:
    compact = re.sub(r"\s+", " ", text or "").strip()
    if len(compact) <= limit:
        return compact
    return compact[: max(0, limit - 3)].rstrip() + "..."


def normalize_name(text: str) -> str:
    compact = re.sub(r"\s+", " ", text or "").strip().lower()
    compact = re.sub(r"[^a-z0-9]+", "_", compact)
    return compact.strip("_")


def parse_date_from_text(text: str) -> tuple[str | None, str]:
    match = re.search(r"\b(20\d{2}|19\d{2})(?:[-/](\d{1,2})(?:[-/](\d{1,2}))?)?\b", text or "")
    if not match:
        return None, "unknown"
    year = match.group(1)
    month = match.group(2)
    day = match.group(3)
    if day and month:
        return f"{year}-{int(month):02d}-{int(day):02d}", "day"
    if month:
        return f"{year}-{int(month):02d}-01", "month"
    return f"{year}-01-01", "year"


def extract_titlecase_candidates(content: str) -> list[str]:
    candidates: list[str] = []
    pattern = re.compile(r"\b(?:[A-Z][a-z0-9]+(?:\s+|$)){2,5}")
    for match in pattern.finditer(content or ""):
        value = sentence_snippet(match.group(0), limit=80).strip()
        if value and value not in candidates:
            candidates.append(value)
    return candidates


load_dotenv_if_available()


class LLMError(RuntimeError):
    pass


class BaseProvider:
    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: float,
        max_output_tokens: int,
        json_mode: bool = False,
        timeout_seconds: int = 120,
        max_retries: int = 0,
        retry_backoff_seconds: float = 1.0,
        retry_max_backoff_seconds: float = 30.0,
    ) -> tuple[str, dict[str, int]]:
        raise NotImplementedError


class OpenAIProvider(BaseProvider):
    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: float,
        max_output_tokens: int,
        json_mode: bool = False,
        timeout_seconds: int = 120,
        max_retries: int = 0,
        retry_backoff_seconds: float = 1.0,
        retry_max_backoff_seconds: float = 30.0,
    ) -> tuple[str, dict[str, int]]:
        from openai import OpenAI

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise LLMError("OPENAI_API_KEY not set")

        client = OpenAI(api_key=api_key, timeout=timeout_seconds)
        request_args: dict[str, Any] = {
            "model": model,
            "input": prompt,
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        }
        if json_mode:
            request_args["text"] = {"format": {"type": "json_object"}}
        response = client.responses.create(**request_args)
        usage = getattr(response, "usage", None)
        usage_dict = {
            "prompt_tokens": getattr(usage, "input_tokens", 0) if usage else 0,
            "completion_tokens": getattr(usage, "output_tokens", 0) if usage else 0,
            "total_tokens": getattr(usage, "total_tokens", 0) if usage else 0,
        }
        if getattr(response, "output_text", None):
            return response.output_text, usage_dict
        raise LLMError("OpenAI response did not include output_text")


class OpenRouterProvider(BaseProvider):
    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: float,
        max_output_tokens: int,
        json_mode: bool = False,
        timeout_seconds: int = 120,
        max_retries: int = 0,
        retry_backoff_seconds: float = 1.0,
        retry_max_backoff_seconds: float = 30.0,
    ) -> tuple[str, dict[str, int]]:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise LLMError("OPENROUTER_API_KEY not set")

        request_payload: dict[str, object] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_output_tokens,
            "provider": {"zdr": True},
        }
        if json_mode:
            request_payload["response_format"] = {"type": "json_object"}

        response = _post_with_retries(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": os.getenv("OPENROUTER_REFERER", "https://local.rationalizer"),
                "X-OpenRouter-Title": os.getenv("OPENROUTER_TITLE", "rationalizer"),
            },
            payload=request_payload,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            retry_backoff_seconds=retry_backoff_seconds,
            retry_max_backoff_seconds=retry_max_backoff_seconds,
        )
        payload = response.json()
        usage = payload.get("usage", {})
        choice = payload.get("choices", [{}])[0]
        message = choice.get("message", {})
        content = message.get("content")
        if not isinstance(content, str):
            raise LLMError("OpenRouter response did not include text content")
        return content, {
            "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
            "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
            "total_tokens": int(usage.get("total_tokens", 0) or 0),
        }


class MockProvider(BaseProvider):
    PASS_RE = re.compile(r"PASS:\s*([a-z_]+)")
    CONTENT_RE = re.compile(r"CONTENT:\n(.+)", re.DOTALL)
    PROFILE_RE = re.compile(r"PROFILE_JSON:\n(.+?)(?:\n\nEVIDENCE_JSON:|\Z)", re.DOTALL)
    EVIDENCE_RE = re.compile(r"EVIDENCE_JSON:\n(.+)", re.DOTALL)

    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: float,
        max_output_tokens: int,
        json_mode: bool = False,
        timeout_seconds: int = 120,
        max_retries: int = 0,
        retry_backoff_seconds: float = 1.0,
        retry_max_backoff_seconds: float = 30.0,
    ) -> tuple[str, dict[str, int]]:
        pass_name = self.PASS_RE.search(prompt)
        content_match = self.CONTENT_RE.search(prompt)
        if not pass_name or not content_match:
            raise LLMError("Mock prompt missing PASS or CONTENT markers")

        content = content_match.group(1)
        name = pass_name.group(1)
        if name == "entities":
            payload = {"records": _mock_entities(content)}
        elif name == "events":
            payload = {"records": _mock_events(content)}
        elif name == "claims":
            payload = {"records": _mock_claims(content)}
        elif name == "metrics":
            payload = {"records": _mock_metrics(content)}
        elif name == "proposal_profile":
            payload = _mock_proposal_profile(content)
        elif name == "proposal_fit_analysis":
            profile_match = self.PROFILE_RE.search(prompt)
            evidence_match = self.EVIDENCE_RE.search(prompt)
            if not profile_match or not evidence_match:
                raise LLMError("Mock prompt missing PROFILE_JSON or EVIDENCE_JSON markers")
            profile_payload = json.loads(profile_match.group(1).strip())
            evidence_payload = json.loads(evidence_match.group(1).strip())
            payload = _mock_proposal_fit_analysis(content, profile_payload, evidence_payload)
        elif name == "transcript_cleanup":
            return _mock_transcript_cleanup(content), {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        elif name == "transcript_filename":
            return _mock_transcript_filename(content), {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        else:
            payload = {"records": []}
        return json.dumps(payload), {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


def _mock_entities(content: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    explicit_patterns = [
        ("organization", re.compile(r"Organization:\s*(.+)", re.IGNORECASE)),
        ("person", re.compile(r"Person:\s*(.+)", re.IGNORECASE)),
        ("project", re.compile(r"Project:\s*(.+)", re.IGNORECASE)),
    ]
    for entity_type, pattern in explicit_patterns:
        for match in pattern.finditer(content):
            name = sentence_snippet(match.group(1), limit=80)
            records.append(
                {
                    "name": name,
                    "entity_type": entity_type,
                    "aliases": [],
                    "description": "",
                    "confidence": 0.9,
                }
            )

    for candidate in extract_titlecase_candidates(content):
        if candidate in {record["name"] for record in records}:
            continue
        records.append(
            {
                "name": candidate,
                "entity_type": "organization",
                "aliases": [],
                "description": "",
                "confidence": 0.55,
            }
        )
    return records[:8]


def _mock_events(content: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    explicit = re.compile(r"Event:\s*(.+?)(?:\s*\|\s*date:\s*([^\|]+))?(?:\s*\|\s*summary:\s*(.+))?$", re.IGNORECASE | re.MULTILINE)
    for match in explicit.finditer(content):
        date_text = match.group(2) or ""
        start_date, precision = parse_date_from_text(date_text or match.group(0))
        records.append(
            {
                "title": sentence_snippet(match.group(1), limit=120),
                "event_type": "milestone",
                "summary": sentence_snippet(match.group(3) or match.group(1), limit=220),
                "start_date": start_date,
                "end_date": None,
                "date_precision": precision,
                "status": "observed",
                "confidence": 0.9,
            }
        )

    sentence_pattern = re.compile(r"([A-Z][^.?!]+?(meeting|report|budget|deadline|launch|submission)[^.?!]*[.?!])", re.IGNORECASE)
    for match in sentence_pattern.finditer(content):
        text = sentence_snippet(match.group(1))
        if any(record["title"] == text for record in records):
            continue
        start_date, precision = parse_date_from_text(text)
        records.append(
            {
                "title": text,
                "event_type": "milestone",
                "summary": text,
                "start_date": start_date,
                "end_date": None,
                "date_precision": precision,
                "status": "observed",
                "confidence": 0.6,
            }
        )
    return records[:8]


def _mock_claims(content: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    explicit = re.compile(
        r"Claim:\s*(.+?)(?:\s*\|\s*subject:\s*([^\|]+))?(?:\s*\|\s*predicate:\s*([^\|]+))?(?:\s*\|\s*object:\s*([^\|]+))?(?:\s*\|\s*date:\s*(.+))?$",
        re.IGNORECASE | re.MULTILINE,
    )
    for match in explicit.finditer(content):
        claim_text = sentence_snippet(match.group(1), limit=180)
        subject = sentence_snippet(match.group(2) or "document", limit=100)
        predicate = normalize_name(match.group(3) or "states") or "states"
        object_text = sentence_snippet(match.group(4) or claim_text, limit=180)
        claim_date, precision = parse_date_from_text(match.group(5) or match.group(0))
        records.append(
            {
                "claim_type": "assertion",
                "subject_type": "entity",
                "subject_name": subject,
                "predicate": predicate,
                "object_text": object_text,
                "object_normalized": {"value": object_text},
                "claim_date": claim_date,
                "date_precision": precision,
                "interpretation_role": "supporting",
                "confidence": 0.9,
            }
        )

    sentence_pattern = re.compile(r"([^.!?]+?(?:was|were|is|approved|reported|submitted)[^.!?]*[.!?])", re.IGNORECASE)
    for match in sentence_pattern.finditer(content):
        sentence = sentence_snippet(match.group(1), limit=180)
        if any(record["object_text"] == sentence for record in records):
            continue
        claim_date, precision = parse_date_from_text(sentence)
        records.append(
            {
                "claim_type": "assertion",
                "subject_type": "document",
                "subject_name": "document",
                "predicate": "states",
                "object_text": sentence,
                "object_normalized": {"value": sentence},
                "claim_date": claim_date,
                "date_precision": precision,
                "interpretation_role": "supporting",
                "confidence": 0.55,
            }
        )
    return records[:10]


def _mock_metrics(content: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    explicit = re.compile(
        r"Metric:\s*(.+?)(?:\s*\|\s*value:\s*([^\|]+))?(?:\s*\|\s*unit:\s*([^\|]+))?(?:\s*\|\s*period:\s*(.+))?$",
        re.IGNORECASE | re.MULTILINE,
    )
    for match in explicit.finditer(content):
        value_text = (match.group(2) or "").strip()
        numeric = re.sub(r"[^0-9.\-]", "", value_text)
        records.append(
            {
                "metric_name": normalize_name(match.group(1)) or "metric",
                "metric_namespace": "document",
                "value_numeric": float(numeric) if numeric else None,
                "value_text": value_text or None,
                "unit": (match.group(3) or "").strip() or None,
                "period_start": parse_date_from_text(match.group(4) or "")[0],
                "period_end": None,
                "date_label": (match.group(4) or "").strip() or None,
                "notes": "",
                "confidence": 0.9,
            }
        )

    pattern = re.compile(r"\b(20\d{2})\b[^\n]{0,40}?\$?([0-9][0-9,]*(?:\.[0-9]+)?)")
    for match in pattern.finditer(content):
        records.append(
            {
                "metric_name": "year_value",
                "metric_namespace": "document",
                "value_numeric": float(match.group(2).replace(",", "")),
                "value_text": match.group(2),
                "unit": "USD" if "$" in match.group(0) else None,
                "period_start": f"{match.group(1)}-01-01",
                "period_end": f"{match.group(1)}-12-31",
                "date_label": match.group(1),
                "notes": "",
                "confidence": 0.55,
            }
        )
    return records[:10]


def _mock_transcript_cleanup(content: str) -> str:
    lines = []
    for raw_line in content.splitlines():
        line = sentence_snippet(raw_line, limit=1000)
        if line:
            lines.append(line)
    return "\n".join(lines)


def _mock_transcript_filename(content: str) -> str:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return "youtube_transcript.md"
    channel = normalize_name(str(payload.get("channel") or "youtube")).title().replace("_", "")
    title = normalize_name(str(payload.get("title") or payload.get("video_id") or "transcript"))
    date = payload.get("publish_date") or payload.get("upload_date")
    pieces = [channel, title[:40].strip("_")]
    if date:
        pieces.append(str(date))
    return "_".join(piece for piece in pieces if piece) + ".md"


def _mock_proposal_profile(content: str) -> dict[str, Any]:
    lines = [line.strip() for line in content.strip().splitlines() if line.strip()]
    title = lines[0].lstrip("#").strip() if lines else sentence_snippet(content, limit=80)
    objective = sentence_snippet(lines[1] if len(lines) > 1 else content, limit=180)
    issue_terms = [
        keyword
        for keyword in ("peace", "finance", "security", "arms", "budget", "research", "campaign", "advocacy")
        if keyword in content.lower()
    ]
    target_actors = [
        keyword
        for keyword in ("government", "banks", "funders", "board", "schools", "media", "donors")
        if keyword in content.lower()
    ]
    geographies = [match.group(0) for match in re.finditer(r"\b(France|Europe|European Union|Global|Paris)\b", content, re.IGNORECASE)]
    if "petition" in content.lower():
        style = "petition campaign"
    elif "report" in content.lower():
        style = "research publication"
    elif "workshop" in content.lower():
        style = "workshop campaign"
    else:
        style = "advocacy campaign"
    novelty = "explicitly novel" if re.search(r"\b(new|novel|first time|shift|pivot)\b", content, re.IGNORECASE) else "not explicitly framed as novel"
    time_match = re.search(r"\b(20\d{2}(?:[-/]\d{2}(?:[-/]\d{2})?)?)\b", content)
    time_horizon = time_match.group(1) if time_match else "unspecified"
    return {
        "proposal_title": title or "Untitled proposal",
        "main_objective": objective or "Objective not specified.",
        "issue_areas": issue_terms or ["general advocacy"],
        "target_geography": geographies[0] if geographies else "unspecified",
        "target_actors": target_actors or ["general public"],
        "campaign_style": style,
        "time_horizon": time_horizon,
        "claimed_novelty": novelty,
    }


def _mock_proposal_fit_analysis(content: str, profile: dict[str, Any], evidence: list[dict[str, Any]]) -> dict[str, Any]:
    similar = [item for item in evidence if item.get("relevance_role") == "similar_campaign"]
    strategic = [item for item in evidence if item.get("relevance_role") == "strategic_shift"]
    dates = [item.get("date") for item in evidence if isinstance(item.get("date"), str) and item.get("date")]
    years = sorted(int(value[:4]) for value in dates if re.match(r"^\d{4}", value))
    latest_year = years[-1] if years else None
    latest_similar_year = max((int(item["date"][:4]) for item in similar if isinstance(item.get("date"), str) and re.match(r"^\d{4}", item["date"])), default=None)

    if not evidence:
        judgment = "unclear due to evidence gaps"
    elif not similar:
        judgment = "meaningful deviation"
    elif latest_year is not None and latest_similar_year is not None and latest_similar_year <= latest_year - 4:
        judgment = "revival of an older pattern"
    elif len(similar) >= 2:
        judgment = "strong continuity"
    else:
        judgment = "partial continuity"

    cited_similar = ", ".join(f"{item['title']} ({item.get('date') or 'Undated'}) [{item['label']}]" for item in similar[:3]) or "No close precedent found."
    cited_shift = ", ".join(f"{item['title']} ({item.get('date') or 'Undated'}) [{item['label']}]" for item in strategic[:3]) or "No clear shift evidence found."
    background = ", ".join(f"[{item['label']}]" for item in evidence[:5]) or "No evidence retained."
    memo = "\n".join(
        [
            f"# Proposal Fit Analysis: {profile.get('proposal_title', 'Untitled proposal')}",
            "",
            "## Bottom line",
            f"- Judgment: {judgment}.",
            f"- Main objective assessed: {profile.get('main_objective', 'unspecified')}.",
            "",
            "## Fit with historical practice",
            f"- Closest historical fit: {cited_similar}",
            "",
            "## Closest precedents",
            f"- Prior campaigns or analogous work: {cited_similar}",
            "",
            "## Evidence of strategic shifts over time",
            f"- Strategic context: {cited_shift}",
            "",
            "## Where the proposal appears novel or divergent",
            f"- Claimed novelty: {profile.get('claimed_novelty', 'unspecified')}.",
            f"- Current reading: {judgment} based on {background}.",
            "",
            "## Confidence / gaps",
            f"- Evidence retained: {len(evidence)} items.",
            "",
            "## Cited evidence",
        ]
        + [f"- [{item['label']}] {item['title']} | {item.get('date') or 'Undated'} | {item.get('citation') or 'unknown'}" for item in evidence]
    )
    return {"summary_judgment": judgment, "memo_markdown": memo}


def build_provider(name: str) -> BaseProvider:
    normalized = name.lower()
    if normalized == "openai":
        return OpenAIProvider()
    if normalized == "openrouter":
        return OpenRouterProvider()
    if normalized == "mock":
        return MockProvider()
    raise LLMError(f"Unsupported provider `{name}` in MVP")


def _post_with_retries(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, object],
    timeout_seconds: int,
    max_retries: int,
    retry_backoff_seconds: float,
    retry_max_backoff_seconds: float,
) -> requests.Response:
    attempts = max_retries + 1
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=timeout_seconds)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as exc:
            last_error = exc
            if not _is_retryable_request_error(exc) or attempt >= attempts:
                break
            sleep_seconds = min(retry_backoff_seconds * (2 ** (attempt - 1)), retry_max_backoff_seconds)
            print(
                f"[llm] {provider_name_from_url(url)} request failed on attempt {attempt}/{attempts}: "
                f"{_format_request_error(provider_name_from_url(url), exc)}. "
                f"Retrying in {sleep_seconds:.1f}s.",
                file=sys.stderr,
                flush=True,
            )
            time.sleep(sleep_seconds)
    print(
        f"[llm] {provider_name_from_url(url)} request failed after {attempts} attempt(s): "
        f"{_format_request_error(provider_name_from_url(url), last_error)}",
        file=sys.stderr,
        flush=True,
    )
    raise LLMError(_format_request_error("OpenRouter", last_error))


def provider_name_from_url(url: str) -> str:
    if "openrouter.ai" in url:
        return "OpenRouter"
    return "LLM"


def _is_retryable_request_error(error: requests.exceptions.RequestException) -> bool:
    if isinstance(
        error,
        (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.ChunkedEncodingError,
            requests.exceptions.ContentDecodingError,
        ),
    ):
        return True
    if isinstance(error, requests.exceptions.HTTPError):
        response = error.response
        status_code = response.status_code if response is not None else None
        return status_code in {408, 409, 425, 429, 500, 502, 503, 504}
    return False


def _format_request_error(provider_name: str, error: Exception | None) -> str:
    if error is None:
        return f"{provider_name} request failed"
    if isinstance(error, requests.exceptions.HTTPError):
        response = error.response
        status_code = response.status_code if response is not None else "unknown"
        reason = response.reason if response is not None else str(error)
        return f"{provider_name} request failed with HTTP {status_code}: {reason}"
    return f"{provider_name} request failed: {error}"


def extract_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)

    try:
        payload = json.loads(stripped)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass

    start = stripped.find("{")
    end = stripped.rfind("}")
    if start >= 0 and end > start:
        try:
            payload = json.loads(stripped[start : end + 1])
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError as exc:
            raise LLMError(f"Could not parse JSON payload: {exc}") from exc

    raise LLMError("Model output did not contain a JSON object")
