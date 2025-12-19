"""
Multi-Provider AI Extractor
Supports: OpenAI, Anthropic Claude, Google Gemini, and Custom OpenAI-compatible APIs
"""

import os
import json
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Provider-specific imports (lazy loaded)
_openai_client = None
_anthropic_client = None
_google_client = None


def get_openai_client(api_key: str, base_url: str = None):
    """Get OpenAI client (also works for OpenAI-compatible APIs)."""
    from openai import OpenAI
    
    kwargs = {"api_key": api_key}
    if base_url:
        kwargs["base_url"] = base_url
    
    return OpenAI(**kwargs)


def get_anthropic_client(api_key: str):
    """Get Anthropic Claude client."""
    try:
        import anthropic
        return anthropic.Anthropic(api_key=api_key)
    except ImportError:
        raise RuntimeError("Anthropic SDK not installed. Run: pip install anthropic")


def get_google_client(api_key: str):
    """Get Google Gemini client."""
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        return genai
    except ImportError:
        raise RuntimeError("Google Generative AI SDK not installed. Run: pip install google-generativeai")


def extract_with_openai(text: str, schema: Dict[str, Any], api_key: str, 
                        base_url: str = None, model: str = "gpt-4o-mini") -> Dict[str, Any]:
    """Extract using OpenAI or OpenAI-compatible API."""
    client = get_openai_client(api_key, base_url)
    fields = ", ".join(schema.keys())

    prompt = f"""Extract the following fields from the text below.

Fields:
{fields}

Rules:
- Return ONLY valid JSON
- Keys must EXACTLY match the field names
- If a value is missing, use null
- Do NOT add extra keys
- Do NOT use markdown or explanation

Text:
\"\"\"
{text}
\"\"\""""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You extract structured document data."},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    raw = response.choices[0].message.content.strip()
    
    # Remove markdown wrappers
    if raw.startswith("```"):
        raw = raw.replace("```json", "").replace("```", "").strip()
    
    return json.loads(raw)


def extract_with_anthropic(text: str, schema: Dict[str, Any], api_key: str) -> Dict[str, Any]:
    """Extract using Anthropic Claude."""
    client = get_anthropic_client(api_key)
    fields = ", ".join(schema.keys())

    prompt = f"""Extract the following fields from the text below.

Fields:
{fields}

Rules:
- Return ONLY valid JSON
- Keys must EXACTLY match the field names
- If a value is missing, use null
- Do NOT add extra keys
- Do NOT use markdown or explanation

Text:
\"\"\"
{text}
\"\"\""""

    message = client.messages.create(
        model="claude-3-haiku-20240307",  # Fast and cheap
        max_tokens=1024,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    raw = message.content[0].text.strip()
    
    if raw.startswith("```"):
        raw = raw.replace("```json", "").replace("```", "").strip()
    
    return json.loads(raw)


def extract_with_google(text: str, schema: Dict[str, Any], api_key: str) -> Dict[str, Any]:
    """Extract using Google Gemini."""
    genai = get_google_client(api_key)
    fields = ", ".join(schema.keys())

    prompt = f"""Extract the following fields from the text below.

Fields:
{fields}

Rules:
- Return ONLY valid JSON
- Keys must EXACTLY match the field names
- If a value is missing, use null
- Do NOT add extra keys
- Do NOT use markdown or explanation

Text:
\"\"\"
{text}
\"\"\""""

    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content(prompt)
    
    raw = response.text.strip()
    
    if raw.startswith("```"):
        raw = raw.replace("```json", "").replace("```", "").strip()
    
    return json.loads(raw)


def extract(text: str, schema: Dict[str, Any], 
            api_key: Optional[str] = None,
            provider: str = "openai",
            custom_endpoint: str = None,
            custom_model: str = None) -> Dict[str, Any]:
    """
    Extract structured fields from OCR text using configured AI provider.
    
    Args:
        text: OCR text to extract from
        schema: Dictionary defining expected fields
        api_key: API key for the provider
        provider: AI provider (openai, anthropic, google, custom)
        custom_endpoint: Custom API endpoint (for local LLMs)
        custom_model: Custom model name
    """
    # Fall back to environment if no key provided
    if not api_key:
        api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key and provider != "custom":
        raise RuntimeError(f"API key not configured for {provider}. Set it in Settings.")

    try:
        if provider == "openai":
            data = extract_with_openai(text, schema, api_key)
        elif provider == "anthropic":
            data = extract_with_anthropic(text, schema, api_key)
        elif provider == "google":
            data = extract_with_google(text, schema, api_key)
        elif provider == "custom":
            # Custom OpenAI-compatible endpoint
            model = custom_model or "gpt-3.5-turbo"
            data = extract_with_openai(text, schema, api_key or "not-needed", 
                                       base_url=custom_endpoint, model=model)
        else:
            # Default to OpenAI
            data = extract_with_openai(text, schema, api_key)
            
    except json.JSONDecodeError as e:
        raise RuntimeError(f"AI returned invalid JSON: {str(e)}")
    except Exception as e:
        raise RuntimeError(f"AI extraction failed ({provider}): {str(e)}")

    # Enforce schema strictly
    output = {}
    for key in schema.keys():
        output[key] = data.get(key)

    return output
