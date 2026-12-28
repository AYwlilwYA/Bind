"""Actual Chromium UI regression using a private copy of the project DB.
No mock backend/graph; all edits hit the real loopback server and checker."""
import json,os,pathlib,re,socket,sqlite3,subprocess,tempfile,time,urllib.request,urllib.error
from playwright.sync_api import sync_playwright,expect
ROOT=pathlib.Path(__file__).resolve().parents[1]
rows=[]
def record(name,**detail):rows.append({"case":name,**detail});print("PASS",name,flush=True)
def backup(source,dest):
    s=sqlite3.connect(source.as_uri()+"?mode=ro",uri=True);d=sqlite3.connect(dest);s.backup(d);d.close();s.close()
def browser_head(page):return int(re.search(r"项目 (\d+)",page.locator("#revision").inner_text()).group(1))
def wait_status(page,text):expect(page.locator("#status")).to_contain_text(text,timeout=10000)
def expect_run(page,value):
    page.locator("#run-btn").click()
    expect(page.locator("#run-result")).to_contain_text('"value": '+str(value),timeout=10000)
    parsed=json.loads(page.locator("#run-result").inner_text());assert parsed["ok"] and parsed["value"]==value,parsed
def open_def(page,did):
    page.locator("#tree").get_by_role("button",name=re.compile(r"^ƒ "+re.escape(did)+r"(?: ·|$)")).click()
    expect(page.locator("#def-title")).to_have_text("ƒ "+did,timeout=10000)
with tempfile.TemporaryDirectory(dir=ROOT,prefix="browser-editor-test-") as tmp:
    tmp=pathlib.Path(tmp);demo=tmp/"demo.sqlite";backup(ROOT/"editor-demo.sqlite",demo)
    master=tmp/"master.sqlite";backup(ROOT/"editor-master.sqlite",master)
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    service=subprocess.Popen(["python3",str(ROOT/"editor/backend.py"),"--port",str(port),"--demo",str(demo),"--master",str(master)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert service.stdout.readline().strip()==url
        try:urllib.request.urlopen(url+"/api/tree?project=demo")
        except urllib.error.HTTPError as e:assert e.code==403
        else:raise AssertionError("untrusted API read accepted")
        record("loopback session token required")
        env={**os.environ,"TMPDIR":str(tmp)}
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"],env=env)
            page=browser.new_page(viewport={"width":1440,"height":1000})
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url);expect(page.locator("#def-title")).to_have_text("ƒ main",timeout=15000)
            expect_run(page,15);record("actual initial main run result",value=15,head=browser_head(page))
            page.get_by_role("button",name="展开 sum_to ↗",exact=True).click()
            expect(page.locator("#def-title")).to_have_text("ƒ sum_to")
            page.screenshot(path=str(ROOT/"evidence/editor-sum.png"),full_page=False)
            a=page.locator('.block[data-path=\'["body",0]\']');b=page.locator('.block[data-path=\'["body",1]\']')
            original=browser_head(page);anchor_a=a.get_attribute("data-anchor");anchor_b=b.get_attribute("data-anchor")
            a.drag_to(b)
            wait_status(page,"已提交真实源对象事务");expect(page.locator("#revision")).to_contain_text("项目 "+str(original+1))
            assert page.locator('.block[data-path=\'["body",1]\']').get_attribute("data-anchor")==anchor_a
            assert page.locator('.block[data-path=\'["body",0]\']').get_attribute("data-anchor")==anchor_b
            expect_run(page,15);record("actual drag reorder, stable object IDs swapped and output15",head=browser_head(page))
            page.locator('.block[data-path=\'["body",1]\']').click(position={"x":20,"y":18})
            page.locator("#note-text").fill("浏览器实测新增便签");page.locator("#add-note").click()
            wait_status(page,"便签已保存");expect(page.locator("#notes")).to_contain_text("浏览器实测新增便签",timeout=10000)
            card=page.locator("#notes .note").filter(has_text="浏览器实测新增便签")
            card.get_by_role("button",name="修改").click();card.locator("textarea").fill("浏览器实测编辑")
            card.get_by_role("button",name="保存").click();wait_status(page,"便签已保存")
            expect(page.locator("#notes")).to_contain_text("浏览器实测编辑",timeout=10000)
            page.locator("#notes .note").filter(has_text="浏览器实测编辑").get_by_role("button",name="删除").click()
            wait_status(page,"便签已保存");expect(page.locator("#notes")).not_to_contain_text("浏览器实测编辑",timeout=10000)
            record("actual browser note add/edit/delete")
            open_def(page,"main")
            page.get_by_role("button",name="调用 add",exact=True).click()
            connector=page.locator(".connector").filter(has_text=re.compile(r"^right",re.MULTILINE))
            # connector includes actual stable parameter type, expression and input.
            connector.locator("input").fill("1");old=browser_head(page)
            connector.get_by_role("button",name="连接 / 替换").click();wait_status(page,"E_BUSINESS")
            assert browser_head(page)==old;expect(page.locator("#impact")).to_contain_text("实际 16");expect_run(page,15)
            record("actual business-failed UI edit preserved old HEAD and value15",head=old)
            connector.get_by_role("button",name="断开").click();wait_status(page,"E_SOURCE")
            expect(page.locator("#impact")).to_contain_text("未对齐端口");expect(page.locator("#impact")).to_contain_text("right")
            assert browser_head(page)==old;record("actual disconnected required port rejected/visible",head=old)
            open_def(page,"probe");page.get_by_role("button",name="常量 2",exact=True).click();page.locator("#object-properties textarea").fill("3")
            page.get_by_role("button",name="提交常量修改").click();wait_status(page,"已提交真实源对象事务")
            expect_run(page,3);record("actual permitted constant edit returned3")
            page.locator("#new-def").click();form=page.locator("#inline-form .form");form.locator("input").first.fill("extra_test")
            form.locator("input").last.fill("4");form.get_by_role("button",name="提交签名").click();wait_status(page,"已提交真实源对象事务")
            open_def(page,"extra_test");expect_run(page,4);record("actual new stable function returned4")
            open_def(page,"main");page.locator("#insert-btn").click();form=page.locator("#inline-form .form");form.locator("input").first.fill("scratch")
            form.get_by_role("button",name="插入并提交").click();wait_status(page,"已提交真实源对象事务")
            expect(page.locator("#flow")).to_contain_text("scratch")
            page.locator('.block[data-path=\'["body",1]\']').click(position={"x":20,"y":15});page.locator("#delete-btn").click();wait_status(page,"已提交真实源对象事务")
            expect(page.locator("#flow")).not_to_contain_text("scratch");expect_run(page,15);record("actual inserted/deleted block and output15")
            open_def(page,"probe");page.locator("#signature-btn").click();form=page.locator("#inline-form .form");form.get_by_role("button",name="移除端口").click()
            form.locator('input[type="checkbox"]').check();form.get_by_role("button",name="提交签名").click();wait_status(page,"已提交真实源对象事务")
            open_def(page,"display_probe");expect_run(page,3);record("actual signature edit + explicit disconnect sync, output3")
            page.locator("#source-btn").click();raw=json.loads(page.locator("#source-text").input_value())
            assert raw["defs"]["probe"]["params"]=={} and raw["defs"]["display_probe"]["body"][0]["value"]["args"]==[]
            assert "extra_test" in raw["defs"] and "notes" not in raw;page.locator("#close-source").click();record("same authoritative source after UI edits")
            page.locator("#project").select_option("master");expect(page.locator("#def-title")).to_have_text("ƒ compile",timeout=30000)
            expect(page.locator("#flow")).to_contain_text("调用定义");expect(page.locator("#insert-btn")).to_be_disabled()
            page.screenshot(path=str(ROOT/"evidence/editor-master.png"),full_page=False)
            page.get_by_role("button",name="展开 check ↗",exact=True).click();expect(page.locator("#def-title")).to_have_text("ƒ check",timeout=30000)
            expect(page.locator("#notes")).to_contain_text("入口静态检查",timeout=15000);record("actual 49-definition graph navigation same DefID / note")
            assert not errors,errors;browser.close()
    finally:
        service.terminate()
        try:service.wait(timeout=10)
        except subprocess.TimeoutExpired:service.kill();service.wait()
        stderr=service.stderr.read()
        if stderr: (ROOT/"evidence/editor-server-stderr.log").write_text(stderr)
(ROOT/"evidence/editor-browser-results.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
print("Passed",len(rows),"actual Chromium UI groups")
