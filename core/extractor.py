import os
import json
from openai import AsyncOpenAI
from .schemas import Product, ProductSpecs

client = AsyncOpenAI()

SYSTEM_PROMPT = """You are an expert e-commerce data extraction engine.
You are given cleaned text and image URLs from a product page.
Your goal is to find the product name, price, and description.

Rules:
1. Extract the product information and return ONLY valid JSON.
2. If a field is truly missing, use null. BUT look very carefully at the provided text, especially any JSON data.
3. Prices must be numeric (no currency symbols). Extract currency separately (e.g. "USD").
4. The image_urls array should contain only image URLs that appear to be product photos.
5. Do not include commentary, markdown, or code fences."""

def build_user_prompt(text: str, images: list, source_url: str) -> str:
    return f"""SOURCE URL: {source_url}

PAGE TEXT:
{text}

IMAGES FOUND ON PAGE:
{json.dumps(images[:30], indent=2)}

Extract the product information as JSON with this exact schema:
{{
  "product_name": string,
  "price": number | null,
  "currency": string,
  "description": string | null,
  "specs": {{
    "weight": string | null,
    "dimensions": string | null,
    "material": string | null,
    "color": string | null
  }},
  "image_urls": string[]
}}"""

async def extract_product(text: str, images: list, source_url: str,
                           model: str = "gpt-4o-mini") -> dict:
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(text, images, source_url)},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content
    return json.loads(raw)