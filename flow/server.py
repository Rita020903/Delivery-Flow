"""Local JSON API, CSV downloads and an explicit static asset list."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from .domain import STATES,ACTIONS,ALLOWED,CATEGORIES,Conflict
from .storage import Store,pack

ASSETS = {
    "/language.js": ("language.js", "text/javascript"),
    "/language.css": ("language.css", "text/css"),
    "/en.js": ("en.js", "text/javascript"),
    "/":("index.html","text/html"),"/style.css":("style.css","text/css"),
        "/app.js":("app.js","text/javascript"),"/case.js":("case.js","text/javascript"),
        "/mark.svg":("mark.svg","image/svg+xml")}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(35)

    def log_message(self,*args):
        pass

    def reply(self,code,data,kind="application/json",download=None):
        raw=data if isinstance(data,bytes) else pack(data).encode()
        self.send_response(code)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if download:
            self.send_header("Content-Disposition",f'attachment; filename="flow-{download}.csv"')
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        try:
            host=self.headers.get("Host","").lower()
            # A link from a README may navigate to the public, static landing page.
            landing=self.command=="GET" and self.path=="/" and self.headers.get("Sec-Fetch-Mode")=="navigate"
            if host not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"} or (not landing and (
                self.headers.get("Origin","http://"+host)!="http://"+host or
                self.headers.get("Sec-Fetch-Site")=="cross-site")):
                return self.reply(403,{"error":"请从本机工作台访问。"})
            parsed=urlsplit(self.path)
            path=parsed.path
            store=self.server.store
            if self.command=="GET":
                if path in ASSETS:
                    name,mime=ASSETS[path]
                    return self.reply(200,(Path(__file__).with_name("static")/name).read_bytes(),mime)
                query={k:v[0] for k,v in parse_qs(parsed.query,max_num_fields=20).items()}
                if path=="/api/export":
                    kind=query.get("kind")
                    raw=store.export(kind,query).encode("utf-8-sig")
                    return self.reply(200,raw,"text/csv",kind)
                if path=="/api/view":
                    return self.reply(200,dict(store.view(query),states=STATES,actions=ACTIONS,
                                               allowed=ALLOWED,categories=CATEGORIES))
                if path=="/api/case":
                    return self.reply(200,store.detail(query.get("id")))
            else:
                if self.headers.get("X-Flow")!="1" or self.headers.get_content_type()!="application/json":
                    return self.reply(403,{"error":"请从本机工作台提交。"})
                length=int(self.headers.get("Content-Length",0))
                if not 0<length<=2200000:
                    return self.reply(413,{"error":"请求长度异常。"})
                data=json.loads(self.rfile.read(length).decode())
                if not isinstance(data,dict):
                    raise ValueError("请提供 JSON 对象。")
                if path=="/api/transition":
                    return self.reply(200,store.transition(data))
                if path=="/api/import":
                    return self.reply(201,store.ingest(data.get("csv")))
            self.reply(404,{"error":"没有这个入口。"})
        except (BrokenPipeError,ConnectionResetError,TimeoutError):
            pass
        except Conflict as ex:
            self.reply(409,{"error":str(ex)})
        except LookupError:
            self.reply(404,{"error":"记录不存在。"})
        except (UnicodeError,RecursionError,json.JSONDecodeError):
            self.reply(400,{"error":"请求编码或格式错误。"})
        except ValueError as ex:
            self.reply(400,{"error":str(ex)[:180]})
        except Exception as ex:
            print("Server error",type(ex).__name__,flush=True)
            self.reply(500,{"error":"无法完成操作，请检查本机数据库。"})
    do_POST=do_GET


class Server(ThreadingHTTPServer):
    def __init__(self,port,folder,empty=False):
        self.store=Store(folder,empty)
        super().__init__(("127.0.0.1",port),Handler)
