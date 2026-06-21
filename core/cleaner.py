from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin
import json

STRIP_TAGS = ["script", "style", "nav", "footer", "header", "form",
              "svg", "iframe", "noscript", "aside"]

def clean_html(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    # 1. Extract JSON-LD structured data BEFORE we strip script tags!
    json_ld_text = ""
    for script in soup.find_all("script", type="application/ld+json"):
        json_ld_text += script.get_text() + "\n"

    # 2. Remove noise tags
    for tag in soup(STRIP_TAGS):
        tag.decompose()

    # 3. Remove common ad / cookie banner classes (Ultra-safe)
    for el in soup.find_all(True):
        if isinstance(el, Tag) and getattr(el, "attrs", None) is not None:
            classes = el.attrs.get("class", [])
            if classes:
                class_str = " ".join(classes).lower()
                if any(cls in class_str for cls in ["ad", "advertisement", "cookie", "popup", "newsletter"]):
                    el.decompose()

    # 4. Extract images (absolute URLs)
    images = []
    for img in soup.find_all("img", src=True):
        src = img["src"]
        if src.startswith("//"):
            src = "https:" + src
        elif src.startswith("/"):
            src = urljoin(base_url, src)
        if src.startswith("http"):
            images.append(src)

    # 5. Extract visible text
    text = soup.get_text(separator="\n", strip=True)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    text = "\n".join(lines)

    # 6. Combine JSON-LD with the visible text
    if json_ld_text:
        text = json_ld_text + "\n\nVISIBLE PAGE TEXT:\n" + text

    # 7. Truncate to keep token costs down (Increased to 20,000)
    MAX_CHARS = 20000
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]

    return {"text": text, "images": images}