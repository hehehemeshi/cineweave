from playwright.sync_api import sync_playwright
B="http://localhost:3300"; O="/home/hello/project/master/MLOPS_assignment2/slides_work/lf/"
with sync_playwright() as p:
    br=p.chromium.launch(executable_path="/usr/bin/google-chrome",headless=True,args=["--disable-gpu","--disable-dev-shm-usage"])
    ctx=br.new_context(viewport={"width":1600,"height":960},device_scale_factor=1.5)
    pg=ctx.new_page(); pg.goto(B+"/auth/sign-in"); pg.wait_for_load_state("networkidle")
    pg.locator("input").first.fill("admin@cineweave.local"); pg.locator("input[type=password]").fill("cineweave123"); pg.locator("input[type=password]").press("Enter")
    pg.wait_for_url(lambda u:"sign-in" not in u)
    def shot(n,path,full=False,act=None):
        pg.goto(B+path); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(2000)
        if act: act(); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(2500)
        pg.screenshot(path=O+n+".png",full_page=full); print("saved",n)
    def seven():
        pg.get_by_text("24 hours").first.click(); pg.wait_for_timeout(600); pg.get_by_role("option",name="7 days").click()
    # close the star banner if present
    shot("dashboard_7d","/project/cineweave",True,seven)
    shot("traces_list","/project/cineweave/traces",False,seven)
    shot("trace_eval","/project/cineweave/traces/cc85adce-2fef-5699-b13d-2b9e25ba6446")
    shot("trace_writer","/project/cineweave/traces/e1181ed9-c631-584c-aa56-565a75e7f437")
    shot("scores","/project/cineweave/scores")
    shot("sessions","/project/cineweave/sessions/elder-thirty")
    br.close()
