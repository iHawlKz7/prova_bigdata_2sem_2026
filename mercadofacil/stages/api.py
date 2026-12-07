"""Estágio api: serviço HTTP real (stdlib, ThreadingHTTPServer) só de consulta.
Um processo próprio, uma thread por requisição => clientes concorrentes."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from mercadofacil.common import read_csv


def load_data(directory):
    for n in ("revenue_by_category.csv", "top_categories.csv", "dashboard_dataset.csv", "pipeline_summary.json"):
        if not os.path.exists(os.path.join(directory, n)):
            raise FileNotFoundError(f"arquivo obrigatório ausente: {n}")
    rc = sorted(
        ({"category": r["category"], "revenue": r["revenue"]} for r in read_csv(os.path.join(directory, "revenue_by_category.csv"))),
        key=lambda d: d["category"],
    )
    dash = sorted(
        (
            {"category": r["category"], "revenue": r["revenue"], "rank": int(r["rank"]), "pct_share": r["pct_share"]}
            for r in read_csv(os.path.join(directory, "dashboard_dataset.csv"))
        ),
        key=lambda d: d["rank"],
    )
    with open(os.path.join(directory, "pipeline_summary.json"), encoding="utf-8") as f:
        summary = json.load(f)
    return {"rc": rc, "dash": dash, "summary": summary}


def make_handler(data):
    by_cat = {d["category"]: d for d in data["rc"]}
    ROUTES = {"/health", "/receita-por-categoria", "/top-categorias", "/resumo"}
    PREFIX = "/receita-por-categoria/"

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "MercadoFacilAPI/1.0"

        def log_message(self, *a):  # silencioso
            pass

        def _send(self, status, obj):
            body = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _path(self):
            p = urlsplit(self.path).path
            return p.rstrip("/") if len(p) > 1 else p

        def _known(self, p):
            return p in ROUTES or (p.startswith(PREFIX) and len(p) > len(PREFIX))

        def do_GET(self):
            p = self._path()
            if p == "/health":
                return self._send(200, {"status": "ok"})
            if p == "/receita-por-categoria":
                return self._send(200, data["rc"])
            if p.startswith(PREFIX) and len(p) > len(PREFIX):
                cat = unquote(p[len(PREFIX):])
                if cat in by_cat:
                    return self._send(200, by_cat[cat])
                return self._send(404, {"erro": f"categoria não encontrada: {cat}"})
            if p == "/top-categorias":
                return self._send(200, data["dash"])
            if p == "/resumo":
                return self._send(200, data["summary"])
            return self._send(404, {"erro": f"caminho não encontrado: {p}"})

        def _other(self):
            p = self._path()
            if self._known(p):
                return self._send(405, {"erro": f"método {self.command} não permitido em {p}"})
            return self._send(404, {"erro": f"caminho não encontrado: {p}"})

        do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _other

        def do_HEAD(self):
            self._other() if self._known(self._path()) else self.do_GET()

    return Handler


def create_server(directory, host="0.0.0.0", port=8000):
    srv = ThreadingHTTPServer((host, port), make_handler(load_data(directory)))
    srv.daemon_threads = True
    srv.request_queue_size = 128
    return srv


def run(input_path, port=8000):
    if not os.path.isdir(input_path):
        raise NotADirectoryError(f"diretório inexistente: {input_path}")
    srv = create_server(input_path, "0.0.0.0", port)
    print(f"API em http://0.0.0.0:{port}", flush=True)
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
