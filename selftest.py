from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from agent import launch, go, batch, emit

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        if self.path == "/set":
            self.send_header("Set-Cookie","pwa_test=ok; Max-Age=3600; Path=/")
        self.end_headers()
        cookie = self.headers.get("Cookie","")
        self.wfile.write(("<html><title>Test</title><body><input id='q'><button onclick=\"document.getElementById('out').innerText=document.getElementById('q').value\">Search</button><p id='out'></p><p>"+cookie+"</p><a href='/set'>Set</a></body></html>").encode())
    def log_message(self,*args): pass

server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
base="http://127.0.0.1:"+str(server.server_port)
try:
    with sync_playwright() as pw:
        c=launch(pw,"selftest")
        try:
            p=c.pages[0]
            rows=batch(p,[{"op":"goto","url":base+"/set"},{"op":"fill","selector":"#q","text":"hello world"},{"op":"click","selector":"button"},{"op":"read"}])
            assert rows[0]["status"]==200
            assert "hello world" in rows[-1]["text"]
            assert rows[-1]["links"][0]["url"]==base+"/set"
        finally: c.close()
        c=launch(pw,"selftest")
        try:
            p=c.pages[0];go(p,base)
            assert "pwa_test=ok" in p.locator("body").inner_text()
        finally: c.close()
    emit({"batch_fill_click_read":"passed","persistent_cookie_reopen":"passed","headless":True})
finally: server.shutdown()
