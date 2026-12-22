"""Capture Langfuse UI screenshots with the system Chrome (headless). Usage: lf_shot.py name=path [...]"""
import sys, uuid
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3300"
OUT = "/home/hello/project/master/MLOPS_assignment2/slides_work/lf/"
pages = [a.split("=", 1) for a in sys.argv[1:]]
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                           args=["--disable-gpu", "--disable-dev-shm-usage"])
    ctx = br.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1.5, color_scheme="light")
    pg = ctx.new_page()
    pg.goto(BASE + "/auth/sign-in")
    pg.wait_for_load_state("networkidle")
    pg.locator("input").first.fill("admin@cineweave.local")
    pg.locator("input[type=password]").fill("cineweave123")
    pg.locator("input[type=password]").press("Enter")
    pg.wait_for_url(lambda u: "sign-in" not in u, timeout=30000)
    for name, path in pages:
        pg.goto(BASE + path)
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=OUT + name + ".png", full_page=False)
        print("saved", name, pg.url)
    br.close()
