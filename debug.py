import asyncio
from dotenv import load_dotenv

# 1. Load environment variables first!
load_dotenv()

# 2. Now it's safe to import your pipeline and OpenAI modules
from core.pipeline import scrape_product
from openai import OpenAI

client = OpenAI()

async def test():
    url = "https://www.allbirds.com/products/mens-dasher-nz-natural-black-blizzard"
    print(f"Scraping {url}...")
    try:
        result = await scrape_product(url)
        print("SUCCESS!")
        print(result)
    except Exception as e:
        print("\n--- ERROR CAUGHT ---")
        print(type(e).__name__)
        print(str(e))
        import traceback
        traceback.print_exc()

asyncio.run(test())