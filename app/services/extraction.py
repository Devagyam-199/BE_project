"""
Document extraction service — calls the engine API
to extract structured data from images.
"""

import json
import logging
import re
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

from app.config import settings
from app.models.schemas import InvoiceData

logger = logging.getLogger(__name__)


def _get_client() -> genai.Client:
    """Create a configured engine client."""
    return genai.Client(api_key=settings.provider_api_key)


def _load_image(file_path: str) -> Image.Image:
    """Load an image file and return a PIL Image."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {file_path}")
    return Image.open(path)


def _clean_json_response(text: str) -> str:
    """
    Strip markdown fences and extraneous text from the model's response.
    Some models wrap JSON in ```json ... ``` despite instructions not to.
    """
    text = text.strip()

    # Remove markdown code fences
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)

    # Find the first '{' and last '}' to extract the JSON object
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace != -1:
        text = text[first_brace:last_brace + 1]

    return text.strip()


def extract_invoice(file_path: str) -> InvoiceData:
    """
    Extract structured invoice data from an image using the engine.

    Args:
        file_path: Path to the invoice image file.

    Returns:
        InvoiceData parsed from the model's JSON response.

    Raises:
        ValueError: If the model returns invalid or unparseable JSON.
    """
    client = _get_client()
    prompt_text = settings.get_prompt()
    image = _load_image(file_path)

    logger.info("Processing document with %s: %s", settings.extraction_engine, file_path)

    response = client.models.generate_content(
        model=settings.extraction_engine,
        contents=[prompt_text, image],
        config=types.GenerateContentConfig(
            temperature=settings.temperature,
            max_output_tokens=settings.max_output_tokens,
        ),
    )

    raw_text = response.text
    logger.debug("Raw engine response length: %d chars", len(raw_text))

    # Parse JSON
    cleaned = _clean_json_response(raw_text)
    try:
        data_dict = json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse model JSON: %s", e)
        logger.error("Cleaned response: %s", cleaned[:500])
        raise ValueError(
            f"Model returned invalid JSON. Parse error: {e}. "
            f"First 200 chars: {cleaned[:200]}"
        ) from e

    # Validate against Pydantic schema
    try:
        invoice_data = InvoiceData.model_validate(data_dict)
    except Exception as e:
        logger.error("Pydantic validation failed: %s", e)
        raise ValueError(f"Extracted JSON does not match schema: {e}") from e

    logger.info("Successfully extracted invoice data from %s", file_path)
    return invoice_data


def extract_invoice_batch(file_paths: list[str]) -> list[tuple[str, InvoiceData | None, str | None]]:
    """
    Extract data from multiple invoice images.

    Returns:
        List of (file_path, InvoiceData or None, error_message or None)
    """
    results = []
    for path in file_paths:
        try:
            data = extract_invoice(path)
            results.append((path, data, None))
        except Exception as e:
            logger.error("Extraction failed for %s: %s", path, e)
            results.append((path, None, str(e)))
    return results
