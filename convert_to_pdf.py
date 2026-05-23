import asyncio
import os
from playwright.async_api import async_playwright

URL = "https://www.qmjianli.com/cvs/26568V74UM70JFNO"
OUTPUT_PDF = "简历_曲文新.pdf"
SCREENSHOT = "简历_preview.png"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Use a wide viewport to match the resume layout (820px content + padding)
        page = await browser.new_page(viewport={"width": 1400, "height": 900})
        
        print("Opening page...")
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        
        # Wait for the resume content to fully render
        print("Waiting for content to render...")
        await page.wait_for_timeout(5000)
        
        title = await page.title()
        print(f"Page title: {title}")
        
        # Set print media to ensure proper rendering for PDF
        await page.emulate_media(media="print")
        await page.wait_for_timeout(2000)
        
        # Take a full-page screenshot first as backup
        await page.screenshot(path=SCREENSHOT, full_page=True)
        screenshot_size = os.path.getsize(SCREENSHOT)
        print(f"Screenshot saved: {SCREENSHOT} ({screenshot_size} bytes)")
        
        # Generate PDF with proper settings
        print("Generating PDF...")
        await page.pdf(
            path=OUTPUT_PDF,
            format="A4",
            print_background=True,
            margin={"top": "10mm", "bottom": "10mm", "left": "10mm", "right": "10mm"},
            prefer_css_page_size=False
        )
        
        pdf_size = os.path.getsize(OUTPUT_PDF)
        print(f"PDF saved: {OUTPUT_PDF} ({pdf_size} bytes)")
        
        # If PDF is still too small, try alternative: screenshot-based PDF
        if pdf_size < 10000:
            print("PDF seems too small, trying screenshot-based approach...")
            # Use img2pdf or just rely on the screenshot
            try:
                from PIL import Image
                img = Image.open(SCREENSHOT)
                # Convert to RGB (PDF doesn't support RGBA)
                if img.mode == 'RGBA':
                    img = img.convert('RGB')
                img.save(OUTPUT_PDF, "PDF", resolution=150.0)
                pdf_size = os.path.getsize(OUTPUT_PDF)
                print(f"Screenshot-based PDF saved: {OUTPUT_PDF} ({pdf_size} bytes)")
            except ImportError:
                print("PIL not available, screenshot saved as PNG instead")
        
        await browser.close()

asyncio.run(main())