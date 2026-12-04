import argparse, json, sys, time, re
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "profiles"

def emit(obj):
    print(json.dumps(obj, ensure_ascii=True, indent=2, default=str), flush=True)

def validate_url(url):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Only http/https navigation is allowed")
    return url

def profile_path(name):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
        raise ValueError("Invalid profile name")
    return PROFILES / name

def launch(pw, name, headed=False):
    path = profile_path(name)
    path.mkdir(parents=True, exist_ok=True)
    for channel in ("msedge", "chrome", None):
        try:
            opts = dict(user_data_dir=str(path), headless=not headed,
                        viewport={"width": 1280, "height": 900},
                        timeout=15000, accept_downloads=False)
            if channel:
                opts["channel"] = channel
            return pw.chromium.launch_persistent_context(**opts)
        except Exception as e:
            last = e
    raise RuntimeError("Browser launch failed: " + str(last))

def snapshot(page, limit=16000):
    return {"url": page.url, "title": page.title(),
            "text": page.locator("body").inner_text(timeout=10000)[:limit],
            "links": page.locator("a[href]").evaluate_all(
                "(xs)=>xs.filter(x=>x.innerText.trim()).slice(0,100).map(x=>({text:x.innerText.trim().slice(0,300),url:x.href}))")}

def go(page, url):
    response = page.goto(validate_url(url), wait_until="domcontentloaded", timeout=25000)
    return response.status if response else None

def batch(page, actions):
    out = []
    for action in actions:
        kind = action["op"]
        if kind == "goto":
            out.append({"op":kind,"status":go(page, action["url"]),"url":page.url})
        elif kind == "read":
            out.append({"op":kind,**snapshot(page,min(40000,int(action.get("limit",16000))))})
        elif kind == "click":
            page.locator(action["selector"]).first.click(timeout=10000)
            out.append({"op":kind,"url":page.url})
        elif kind == "fill":
            page.locator(action["selector"]).first.fill(action["text"],timeout=10000)
            out.append({"op":kind,"ok":True})
        elif kind == "press":
            page.locator(action["selector"]).first.press(action["key"],timeout=10000)
            out.append({"op":kind,"url":page.url})
        elif kind == "wait":
            page.locator(action["selector"]).first.wait_for(timeout=15000)
            out.append({"op":kind,"ok":True})
        elif kind == "scroll":
            page.mouse.wheel(0,max(-5000,min(5000,int(action.get("dy",800)))))
            out.append({"op":kind,"ok":True})
        else:
            raise ValueError("Unknown operation: "+kind)
    return out

def discourse_search(ctx, base, queries, max_results):
    results = []
    for q in queries:
        url = base.rstrip("/") + "/search.json?" + urlencode({"q":q})
        response = ctx.request.get(validate_url(url),timeout=20000)
        row={"query":q,"status":response.status,"url":url}
        if response.ok:
            data=response.json()
            topics={x["id"]:x for x in data.get("topics",[])}
            row["posts"]=[]
            for post in data.get("posts",[])[:max_results]:
                t=topics.get(post.get("topic_id"),{})
                row["posts"].append({"title":t.get("title"),"topic_id":post.get("topic_id"),
                  "url":base.rstrip("/")+"/t/"+str(post.get("topic_id"))+"/"+str(post.get("post_number",1)),
                  "excerpt":post.get("blurb"),"created_at":post.get("created_at") or t.get("created_at")})
        else:
            row["error"]=response.text()[:500]
        results.append(row)
        if response.status in (401,403,429): break
        time.sleep(0.7)
    return results

def main():
    ap=argparse.ArgumentParser(description="Private local web agent; headless by default.")
    ap.add_argument("--profile",default="default")
    sub=ap.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("read");p.add_argument("url")
    p=sub.add_parser("batch");p.add_argument("file")
    p=sub.add_parser("login");p.add_argument("url");p.add_argument("--confirm-visible",action="store_true")
    p=sub.add_parser("search-discourse");p.add_argument("base");p.add_argument("queries",nargs="+");p.add_argument("--limit",type=int,default=15)
    args=ap.parse_args()
    if args.cmd=="login" and not args.confirm_visible:
        raise ValueError("Manual login requires --confirm-visible; starts a separate visible browser.")
    with sync_playwright() as pw:
        ctx=launch(pw,args.profile,args.cmd=="login")
        try:
            page=ctx.pages[0] if ctx.pages else ctx.new_page()
            if args.cmd=="login":
                go(page,args.url)
                print("Sign in in the dedicated browser, then press Enter here to save and close.",flush=True)
                input()
                emit({"ok":True,"profile":args.profile,"url":page.url})
            elif args.cmd=="read":
                status=go(page,args.url)
                emit({"status":status,**snapshot(page)})
            elif args.cmd=="batch":
                emit(batch(page,json.loads(Path(args.file).read_text(encoding="utf-8-sig"))))
            else:
                emit(discourse_search(ctx,args.base,args.queries,max(1,min(40,args.limit))))
        finally:
            ctx.close()

if __name__=="__main__":
    try: main()
    except Exception as e:
        emit({"error":str(e),"type":type(e).__name__})
        sys.exit(1)
