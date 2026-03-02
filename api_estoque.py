"""
API REST para integração com o estoque
--------------------------------------

Servidor que roda no PC e permite que o app mobile (ou outros clientes)
conectem na mesma rede WiFi para consultar produtos e registrar vendas.

Execute e use o IP do PC no celular: http://SEU_IP:5000
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

DB_PATH = Path(__file__).with_name("estoque.db")

app = Flask(__name__, static_folder="mobile_scanner", static_url_path="")
CORS(app)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    """Serve a página do scanner mobile."""
    return send_from_directory("mobile_scanner", "index.html")


# --- API (definidas antes do catch-all) ---

@app.route("/api/produto/<codigo>", methods=["GET"])
def buscar_produto(codigo):
    """Busca produto pelo código de barras."""
    codigo = codigo.strip()
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """SELECT id, nome, preco_venda, preco, estoque, codigo_barras
           FROM produtos
           WHERE TRIM(COALESCE(codigo_barras, '')) = ?""",
        (codigo,),
    )
    row = cur.fetchone()

    if not row:
        cur.execute(
            """SELECT id, nome, preco_venda, preco, estoque, codigo_barras
               FROM produtos
               WHERE REPLACE(COALESCE(codigo_barras, ''), ' ', '') = ?""",
            (codigo.replace(" ", ""),),
        )
        row = cur.fetchone()

    if not row:
        conn.close()
        return jsonify({"ok": False, "erro": "Produto não encontrado"}), 404

    conn.close()
    return jsonify({
        "ok": True,
        "produto": {
            "id": row["id"],
            "nome": row["nome"],
            "preco": row["preco_venda"] if row["preco_venda"] and row["preco_venda"] > 0 else (row["preco"] or 0),
            "estoque": row["estoque"] or 0,
        }
    })


@app.route("/api/venda", methods=["POST"])
def registrar_venda():
    """
    Registra venda e dá baixa no estoque.
    Body JSON: { "codigo_barras": "...", "quantidade": 1 }
    """
    data = request.get_json() or {}
    codigo = (data.get("codigo_barras") or "").strip()
    qtd = int(data.get("quantidade") or 1)

    if not codigo:
        return jsonify({"ok": False, "erro": "Código de barras obrigatório"}), 400

    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """SELECT id, nome, preco_venda, preco, estoque
           FROM produtos
           WHERE TRIM(COALESCE(codigo_barras, '')) = ?
              OR REPLACE(COALESCE(codigo_barras, ''), ' ', '') = ?""",
        (codigo, codigo.replace(" ", "")),
    )
    row = cur.fetchone()

    if not row:
        conn.close()
        return jsonify({"ok": False, "erro": "Produto não encontrado"}), 404

    prod_id = row["id"]
    nome = row["nome"]
    preco = row["preco_venda"] if row["preco_venda"] and row["preco_venda"] > 0 else (row["preco"] or 0)
    estoque = row["estoque"] or 0

    if qtd < 1:
        conn.close()
        return jsonify({"ok": False, "erro": "Quantidade inválida"}), 400

    if qtd > estoque:
        conn.close()
        return jsonify({
            "ok": False,
            "erro": f"Estoque insuficiente (disponível: {estoque})",
            "estoque": estoque,
        }), 400

    data_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute(
        "INSERT INTO vendas (produto_id, quantidade, data) VALUES (?, ?, ?)",
        (prod_id, qtd, data_str),
    )
    cur.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (qtd, prod_id))

    conn.commit()
    conn.close()

    total = qtd * preco
    return jsonify({
        "ok": True,
        "venda": {
            "produto": nome,
            "quantidade": qtd,
            "preco_unitario": preco,
            "total": total,
        }
    })


@app.route("/api/status", methods=["GET"])
def status():
    """Verifica se a API está online."""
    return jsonify({"ok": True, "mensagem": "API do estoque online"})


@app.route("/<path:path>")
def static_files(path):
    """Arquivos estáticos do scanner mobile."""
    return send_from_directory("mobile_scanner", path)


if __name__ == "__main__":
    import socket
    host = "0.0.0.0"
    port = 5000
    try:
        ip = [a for a in socket.gethostbyname_ex(socket.gethostname())[2] if not a.startswith("127.")][0]
    except Exception:
        ip = "localhost"
    print("=" * 50)
    print("API do Estoque - Servidor rodando")
    print("=" * 50)
    print(f"No celular, abra: http://{ip}:{port}")
    print("(Celular e PC devem estar na mesma rede WiFi)")
    print("=" * 50)
    app.run(host=host, port=port, debug=False, threaded=True)
