"""OpenAI LLM client wrapper with retries, structured output, and vision support."""

from __future__ import annotations

import base64
import copy
import logging
from pathlib import Path
from typing import Type, TypeVar

from openai import OpenAI
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def _make_strict_schema(schema: dict) -> dict:
    """
    Recursively add 'additionalProperties: false' and ensure 'required'
    lists all properties on every object in the schema.
    Required by OpenAI's strict JSON schema mode.
    """
    schema = copy.deepcopy(schema)

    def _process(node: dict) -> dict:
        if not isinstance(node, dict):
            return node

        node_type = node.get("type")

        # Process object nodes
        if node_type == "object" or "properties" in node:
            node["additionalProperties"] = False
            props = node.get("properties", {})
            # Ensure all properties are listed in required
            if props:
                node["required"] = list(props.keys())
            # Recurse into properties
            for key in props:
                props[key] = _process(props[key])

        # Process array items
        if "items" in node:
            node["items"] = _process(node["items"])

        # Process anyOf / oneOf / allOf (Pydantic uses anyOf for Optional)
        for key in ("anyOf", "oneOf", "allOf"):
            if key in node:
                node[key] = [_process(sub) for sub in node[key]]

        # Process $defs (Pydantic's schema definitions)
        if "$defs" in node:
            for def_key in node["$defs"]:
                node["$defs"][def_key] = _process(node["$defs"][def_key])

        return node

    return _process(schema)


def structured_completion(
    system_prompt: str,
    user_prompt: str,
    response_model: Type[T],
    model: str | None = None,
    temperature: float = 0.1,
    max_retries: int = 2,
) -> T:
    """
    Call the LLM and parse the response into a Pydantic model.
    Uses OpenAI's response_format with json_schema for guaranteed structure.
    """
    client = get_client()
    model = model or settings.openai_model

    raw_schema = response_model.model_json_schema()
    strict_schema = _make_strict_schema(raw_schema)

    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_model.__name__,
                        "strict": True,
                        "schema": strict_schema,
                    },
                },
            )
            raw = response.choices[0].message.content
            parsed = response_model.model_validate_json(raw)
            return parsed

        except Exception as e:
            logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
            if attempt == max_retries:
                raise
    raise RuntimeError("Unreachable")


def vision_structured_completion(
    system_prompt: str,
    user_prompt: str,
    image_path: Path | None = None,
    image_bytes: bytes | None = None,
    image_mime: str = "image/png",
    response_model: Type[T] | None = None,
    model: str | None = None,
    temperature: float = 0.1,
) -> T | str:
    """
    Call GPT-4o with an image (vision) and optionally parse into a Pydantic model.
    """
    client = get_client()
    model = model or settings.openai_model

    # Build image data URL
    if image_path:
        with open(image_path, "rb") as f:
            image_bytes = f.read()
        suffix = image_path.suffix.lower()
        mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
        image_mime = mime_map.get(suffix, "image/png")

    if image_bytes is None:
        raise ValueError("Either image_path or image_bytes must be provided")

    b64 = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{image_mime};base64,{b64}"

    content = [
        {"type": "text", "text": user_prompt},
        {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
    ]

    kwargs: dict = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content},
        ],
        "max_tokens": 4096,
    }

    if response_model:
        raw_schema = response_model.model_json_schema()
        strict_schema = _make_strict_schema(raw_schema)
        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": response_model.__name__,
                "strict": True,
                "schema": strict_schema,
            },
        }

    response = client.chat.completions.create(**kwargs)
    raw = response.choices[0].message.content

    if response_model:
        return response_model.model_validate_json(raw)
    return raw


def get_embeddings(texts: list[str], model: str | None = None) -> list[list[float]]:
    """Get embeddings for a batch of texts."""
    client = get_client()
    model = model or settings.openai_embedding_model

    response = client.embeddings.create(input=texts, model=model)
    return [item.embedding for item in response.data]


def get_embedding(text: str, model: str | None = None) -> list[float]:
    """Get embedding for a single text."""
    return get_embeddings([text], model)[0]
