#!/usr/bin/env python3
"""App Store screenshots from the real app: iPhone 6.9" (1320x2868) and 13" iPad (2064x2752).

Usage: python3 tools/store_shots.py [OUT_DIR]   (serve site/ on port 8765 first)
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout_shots import shoot  # noqa: E402
from playwright.async_api import async_playwright


async def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "store-shots"
    os.makedirs(out, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for name, w, h, dsf in (("iphone69", 440, 956, 3), ("ipad13", 1032, 1376, 2)):
            errs = await shoot(b, out, name, w, h, dsf)
            print(name, "errors: " + "; ".join(errs) if errs else "ok")
        await b.close()


if __name__ == "__main__":
    asyncio.run(main())
