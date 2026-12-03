"""Vérification : ouvre le site publié comme un iPhone, onglet Direct > Vent, et décrit ce qui s'affiche."""
import asyncio
from playwright.async_api import async_playwright

URL = "https://pierreaugry-stack.github.io/quel-spot-oleron/#direct"


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(**pw.devices["iPhone 13"], color_scheme="dark")
        p = await ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        await p.goto(URL, wait_until="networkidle", timeout=90000)
        await p.wait_for_timeout(6000)
        print("scripts :", await p.evaluate("[...document.scripts].map(s => s.src.split('/').pop()).join(' ')"))
        print("catégorie vent active :", await p.evaluate("document.querySelector('[data-dcat=vent]')?.getAttribute('aria-pressed')"))
        print("liste :", (await p.inner_text("#dlist"))[:600].replace("\n", " | "))
        print("rose des vents :", await p.locator(".wdial").count(), "· carte héro :", await p.locator(".bhero").count())
        print("fiche :", (await p.inner_text("#ddetail"))[:900].replace("\n", " | "))
        await p.screenshot(path="direct-vent.png", full_page=True)
        if await p.locator(".bhero").count():
            await p.locator(".bhero").screenshot(path="hero-vent.png")
        print("erreurs :", errs[:15])
        await b.close()


asyncio.run(main())
