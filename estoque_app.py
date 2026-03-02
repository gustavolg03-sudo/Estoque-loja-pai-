"""
Aplicativo leve de controle de estoque e vendas
------------------------------------------------

- Preço de compra (média dos fornecedores) e preço de venda
- Classificação: UNIDADE, PACK, CAIXA
- Alerta quando estoque está acabando (por estoque mínimo por produto)
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
from pathlib import Path


DB_PATH = Path(__file__).with_name("estoque.db")

# Classificações e estoque mínimo padrão por tipo
CLASSIFICACOES = ("UNIDADE", "PACK", "CAIXA")
ESTOQUE_MINIMO_PADRAO = {"UNIDADE": 10, "PACK": 5, "CAIXA": 2}


def inicializar_banco():
    """Cria o banco de dados e tabelas, se não existirem."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            preco REAL NOT NULL DEFAULT 0,
            preco_compra REAL NOT NULL DEFAULT 0,
            preco_venda REAL NOT NULL DEFAULT 0,
            estoque INTEGER NOT NULL DEFAULT 0,
            classificacao TEXT NOT NULL DEFAULT 'UNIDADE',
            estoque_minimo INTEGER NOT NULL DEFAULT 10,
            codigo_barras TEXT DEFAULT ''
        )
        """
    )

    # Migração: adicionar novas colunas se a tabela antiga existir
    cur.execute("PRAGMA table_info(produtos)")
    colunas = [r[1] for r in cur.fetchall()]

    if "preco_compra" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN preco_compra REAL NOT NULL DEFAULT 0")
        except sqlite3.OperationalError:
            pass
    if "preco_venda" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN preco_venda REAL")
            cur.execute("UPDATE produtos SET preco_venda = preco WHERE preco_venda IS NULL")
            cur.execute("UPDATE produtos SET preco_venda = 0 WHERE preco_venda IS NULL")
        except sqlite3.OperationalError:
            pass
    if "classificacao" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN classificacao TEXT NOT NULL DEFAULT 'UNIDADE'")
        except sqlite3.OperationalError:
            pass
    if "estoque_minimo" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN estoque_minimo INTEGER NOT NULL DEFAULT 10")
        except sqlite3.OperationalError:
            pass
    if "codigo_barras" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN codigo_barras TEXT DEFAULT ''")
        except sqlite3.OperationalError:
            pass

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produto_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            data TEXT NOT NULL,
            FOREIGN KEY (produto_id) REFERENCES produtos (id)
        )
        """
    )

    conn.commit()
    conn.close()


class EstoqueApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Controle de Estoque e Vendas")
        self.geometry("980x580")
        self.minsize(860, 520)

        # Conexão com o banco
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row

        self._criar_widgets()
        self._carregar_produtos()
        self._atualizar_dashboard()
        self.after(100, self._verificar_alertas_estoque)  # Alerta ao abrir

    # ------------------------------------------------------------------ #
    # Construção da interface
    # ------------------------------------------------------------------ #
    def _criar_widgets(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True)

        self.frame_produtos = ttk.Frame(notebook, padding=10)
        self.frame_dashboard = ttk.Frame(notebook, padding=10)

        notebook.add(self.frame_produtos, text="Produtos / Estoque")
        notebook.add(self.frame_dashboard, text="Dashboard de Vendas")

        self._criar_tela_produtos()
        self._criar_tela_dashboard()

    def _criar_tela_produtos(self):
        # Topo: formulário
        form = ttk.Frame(self.frame_produtos)
        form.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(form, text="Nome:").grid(row=0, column=0, sticky="w")
        self.nome_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.nome_var, width=35).grid(
            row=0, column=1, padx=5, pady=2, sticky="w"
        )

        ttk.Label(form, text="Preço compra (R$):").grid(row=0, column=2, sticky="w")
        self.preco_compra_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.preco_compra_var, width=10).grid(
            row=0, column=3, padx=5, pady=2, sticky="w"
        )

        ttk.Label(form, text="Preço venda (R$):").grid(row=0, column=4, sticky="w")
        self.preco_venda_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.preco_venda_var, width=10).grid(
            row=0, column=5, padx=5, pady=2, sticky="w"
        )

        ttk.Label(form, text="Estoque:").grid(row=1, column=0, sticky="w")
        self.estoque_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.estoque_var, width=8).grid(
            row=1, column=1, padx=5, pady=2, sticky="w"
        )

        ttk.Label(form, text="Classificação:").grid(row=1, column=2, sticky="w")
        self.classificacao_var = tk.StringVar(value="UNIDADE")
        self.combo_classificacao = ttk.Combobox(
            form, textvariable=self.classificacao_var, values=CLASSIFICACOES,
            state="readonly", width=10
        )
        self.combo_classificacao.grid(row=1, column=3, padx=5, pady=2, sticky="w")
        self.combo_classificacao.bind("<<ComboboxSelected>>", self._on_classificacao_change)

        ttk.Label(form, text="Est. mínimo:").grid(row=1, column=4, sticky="w")
        self.estoque_minimo_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.estoque_minimo_var, width=8).grid(
            row=1, column=5, padx=5, pady=2, sticky="w"
        )

        ttk.Label(form, text="Cód. barras:").grid(row=2, column=0, sticky="w")
        self.codigo_barras_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.codigo_barras_var, width=20).grid(
            row=2, column=1, padx=5, pady=2, sticky="w"
        )

        # Botões principais
        btns = ttk.Frame(self.frame_produtos)
        btns.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(btns, text="Novo produto", command=self._novo_produto).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Salvar / Atualizar", command=self._salvar_produto).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Excluir", command=self._excluir_produto).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Registrar venda...", command=self._registrar_venda).pack(
            side=tk.LEFT, padx=10
        )
        ttk.Button(btns, text="Verificar estoque baixo", command=self._verificar_alertas_estoque).pack(
            side=tk.LEFT, padx=2
        )

        # Centro: tabela de produtos
        tabela_frame = ttk.Frame(self.frame_produtos)
        tabela_frame.pack(fill=tk.BOTH, expand=True)

        colunas = ("id", "nome", "cod_barras", "preco_compra", "preco_venda", "classificacao", "estoque", "est_min", "vendido", "faturamento")

        self.tree = ttk.Treeview(
            tabela_frame,
            columns=colunas,
            show="headings",
            selectmode="browse",
        )

        self.tree.heading("id", text="ID")
        self.tree.column("id", width=36, anchor=tk.CENTER)

        self.tree.heading("nome", text="Produto")
        self.tree.column("nome", width=180, anchor=tk.W)

        self.tree.heading("cod_barras", text="Cód. barras")
        self.tree.column("cod_barras", width=100, anchor=tk.W)

        self.tree.heading("preco_compra", text="Preço compra")
        self.tree.column("preco_compra", width=75, anchor=tk.E)

        self.tree.heading("preco_venda", text="Preço venda")
        self.tree.column("preco_venda", width=75, anchor=tk.E)

        self.tree.heading("classificacao", text="Tipo")
        self.tree.column("classificacao", width=70, anchor=tk.CENTER)

        self.tree.heading("estoque", text="Estoque")
        self.tree.column("estoque", width=60, anchor=tk.E)

        self.tree.heading("est_min", text="Mín.")
        self.tree.column("est_min", width=45, anchor=tk.E)

        self.tree.heading("vendido", text="Vendido")
        self.tree.column("vendido", width=65, anchor=tk.E)

        self.tree.heading("faturamento", text="Faturamento")
        self.tree.column("faturamento", width=90, anchor=tk.E)

        vsb = ttk.Scrollbar(tabela_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tabela_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscroll=vsb.set, xscroll=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        tabela_frame.rowconfigure(0, weight=1)
        tabela_frame.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # Rodapé: totais simples
        self.status_var = tk.StringVar()
        ttk.Label(
            self.frame_produtos, textvariable=self.status_var, anchor="w"
        ).pack(fill=tk.X, pady=(6, 0))

    def _criar_tela_dashboard(self):
        topo = ttk.Frame(self.frame_dashboard)
        topo.pack(fill=tk.X)

        ttk.Label(
            topo, text="Resumo das vendas (todas as datas)", font=("Segoe UI", 11, "bold")
        ).pack(side=tk.LEFT)

        ttk.Button(
            topo, text="Atualizar", command=self._atualizar_dashboard
        ).pack(side=tk.RIGHT)

        # Números grandes
        numeros = ttk.Frame(self.frame_dashboard)
        numeros.pack(fill=tk.X, pady=10)

        self.total_itens_var = tk.StringVar()
        self.total_faturamento_var = tk.StringVar()

        caixa1 = ttk.LabelFrame(numeros, text="Total de itens vendidos")
        caixa1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        ttk.Label(
            caixa1, textvariable=self.total_itens_var, font=("Segoe UI", 16, "bold")
        ).pack(pady=10)

        caixa2 = ttk.LabelFrame(numeros, text="Faturamento total")
        caixa2.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        ttk.Label(
            caixa2, textvariable=self.total_faturamento_var, font=("Segoe UI", 16, "bold")
        ).pack(pady=10)

        # Tabela com top produtos
        tabela_frame = ttk.LabelFrame(
            self.frame_dashboard, text="Produtos mais vendidos (por quantidade)"
        )
        tabela_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        colunas = ("pos", "nome", "vendido", "faturamento")
        self.tree_dash = ttk.Treeview(
            tabela_frame, columns=colunas, show="headings", selectmode="none"
        )
        self.tree_dash.heading("pos", text="#")
        self.tree_dash.column("pos", width=30, anchor=tk.CENTER)

        self.tree_dash.heading("nome", text="Produto")
        self.tree_dash.column("nome", width=320, anchor=tk.W)

        self.tree_dash.heading("vendido", text="Vendido (un)")
        self.tree_dash.column("vendido", width=120, anchor=tk.E)

        self.tree_dash.heading("faturamento", text="Faturamento (R$)")
        self.tree_dash.column("faturamento", width=150, anchor=tk.E)

        vsb = ttk.Scrollbar(tabela_frame, orient="vertical", command=self.tree_dash.yview)
        self.tree_dash.configure(yscroll=vsb.set)

        self.tree_dash.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        tabela_frame.rowconfigure(0, weight=1)
        tabela_frame.columnconfigure(0, weight=1)

    # ------------------------------------------------------------------ #
    # Operações com o banco
    # ------------------------------------------------------------------ #
    def _carregar_produtos(self):
        self.tree.delete(*self.tree.get_children())

        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT
                p.id,
                p.nome,
                COALESCE(p.codigo_barras, '') AS codigo_barras,
                COALESCE(p.preco_compra, 0) AS preco_compra,
                COALESCE(p.preco_venda, p.preco, 0) AS preco_venda,
                COALESCE(p.classificacao, 'UNIDADE') AS classificacao,
                p.estoque,
                COALESCE(p.estoque_minimo, 10) AS estoque_minimo,
                COALESCE(SUM(v.quantidade), 0) AS vendido,
                COALESCE(SUM(v.quantidade), 0) * COALESCE(p.preco_venda, p.preco, 0) AS faturamento
            FROM produtos p
            LEFT JOIN vendas v ON v.produto_id = p.id
            GROUP BY p.id, p.nome, p.codigo_barras, p.preco, p.preco_compra, p.preco_venda, p.estoque, p.classificacao, p.estoque_minimo
            ORDER BY p.nome COLLATE NOCASE
            """
        )

        total_produtos = 0
        total_estoque = 0

        for row in cur.fetchall():
            total_produtos += 1
            total_estoque += row["estoque"]
            self.tree.insert(
                "",
                tk.END,
                iid=str(row["id"]),
                values=(
                    row["id"],
                    row["nome"],
                    row["codigo_barras"] or "",
                    f"{row['preco_compra']:.2f}",
                    f"{row['preco_venda']:.2f}",
                    row["classificacao"],
                    row["estoque"],
                    row["estoque_minimo"],
                    row["vendido"],
                    f"{row['faturamento']:.2f}",
                ),
            )

        self.status_var.set(
            f"Produtos cadastrados: {total_produtos}    Estoque total (unidades): {total_estoque}"
        )

    def _verificar_alertas_estoque(self):
        """Exibe mensagem quando há produtos com estoque abaixo do mínimo."""
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT id, nome, estoque, estoque_minimo, classificacao
            FROM produtos
            WHERE estoque <= estoque_minimo AND estoque_minimo > 0
            ORDER BY estoque ASC
            """
        )
        baixos = cur.fetchall()
        if not baixos:
            return

        mensagens = []
        for r in baixos:
            mensagens.append(
                f"• {r['nome']} ({r['classificacao']}): estoque {r['estoque']} (mín. {r['estoque_minimo']})"
            )
        texto = "\n".join(mensagens[:15])
        if len(mensagens) > 15:
            texto += f"\n... e mais {len(mensagens) - 15} produto(s)"
        messagebox.showwarning(
            "Estoque baixo",
            "Os seguintes produtos estão com estoque abaixo ou no limite mínimo:\n\n" + texto,
        )

    def _salvar_produto(self):
        nome = self.nome_var.get().strip()
        if not nome:
            messagebox.showwarning("Atenção", "Informe o nome do produto.")
            return

        try:
            preco_compra = float(self.preco_compra_var.get().replace(",", ".") or 0)
        except ValueError:
            messagebox.showwarning("Atenção", "Preço de compra inválido.")
            return

        try:
            preco_venda = float(self.preco_venda_var.get().replace(",", ".") or 0)
        except ValueError:
            messagebox.showwarning("Atenção", "Preço de venda inválido.")
            return

        try:
            estoque = int(self.estoque_var.get() or 0)
        except ValueError:
            messagebox.showwarning("Atenção", "Estoque deve ser um número inteiro.")
            return

        classificacao = self.classificacao_var.get() or "UNIDADE"
        if classificacao not in CLASSIFICACOES:
            classificacao = "UNIDADE"

        try:
            estoque_minimo = int(self.estoque_minimo_var.get() or 0)
        except ValueError:
            messagebox.showwarning("Atenção", "Estoque mínimo deve ser um número inteiro.")
            return

        preco = preco_venda  # mantém 'preco' para compatibilidade

        cur = self.conn.cursor()

        codigo_barras = self.codigo_barras_var.get().strip()

        item_sel = self.tree.selection()
        if item_sel:
            prod_id = int(item_sel[0])
            cur.execute(
                """UPDATE produtos SET nome = ?, preco = ?, preco_compra = ?, preco_venda = ?,
                   estoque = ?, classificacao = ?, estoque_minimo = ?, codigo_barras = ? WHERE id = ?""",
                (nome, preco, preco_compra, preco_venda, estoque, classificacao, estoque_minimo, codigo_barras, prod_id),
            )
        else:
            cur.execute(
                """INSERT INTO produtos (nome, preco, preco_compra, preco_venda, estoque,
                   classificacao, estoque_minimo, codigo_barras) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (nome, preco, preco_compra, preco_venda, estoque, classificacao, estoque_minimo, codigo_barras),
            )

        self.conn.commit()
        self._carregar_produtos()
        self._atualizar_dashboard()
        self._novo_produto(limpar_selecao=True)

    def _excluir_produto(self):
        item_sel = self.tree.selection()
        if not item_sel:
            messagebox.showinfo("Informação", "Selecione um produto para excluir.")
            return

        prod_id = int(item_sel[0])

        if messagebox.askyesno(
            "Confirmar exclusão",
            "Deseja realmente excluir este produto?\nAs vendas registradas serão mantidas para histórico.",
        ):
            cur = self.conn.cursor()
            cur.execute("DELETE FROM produtos WHERE id = ?", (prod_id,))
            self.conn.commit()
            self._carregar_produtos()
            self._atualizar_dashboard()
            self._novo_produto(limpar_selecao=True)

    def _registrar_venda(self):
        item_sel = self.tree.selection()
        if not item_sel:
            messagebox.showinfo("Informação", "Selecione um produto para registrar a venda.")
            return

        prod_id = int(item_sel[0])
        valores = self.tree.item(item_sel[0], "values")
        nome_produto = valores[1]  # nome

        # Pergunta quantidade
        try:
            qtd = simpledialog.askinteger(
                "Registrar venda",
                f"Quantidade vendida de '{nome_produto}':",
                minvalue=1,
                parent=self,
            )
        except Exception:
            return

        if not qtd:
            return

        cur = self.conn.cursor()

        # Verifica estoque
        cur.execute("SELECT estoque FROM produtos WHERE id = ?", (prod_id,))
        row = cur.fetchone()
        estoque_atual = row["estoque"] if row else 0

        if qtd > estoque_atual:
            if not messagebox.askyesno(
                "Estoque insuficiente",
                f"Quantidade maior que o estoque atual ({estoque_atual}).\n"
                f"Deseja registrar mesmo assim?",
            ):
                return

        data_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "INSERT INTO vendas (produto_id, quantidade, data) VALUES (?, ?, ?)",
            (prod_id, qtd, data_str),
        )

        # Atualiza estoque
        cur.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
            (qtd, prod_id),
        )

        self.conn.commit()
        self._carregar_produtos()
        self._atualizar_dashboard()
        self._verificar_alertas_estoque()

    # ------------------------------------------------------------------ #
    # Dashboard
    # ------------------------------------------------------------------ #
    def _atualizar_dashboard(self):
        cur = self.conn.cursor()

        # Totais gerais
        cur.execute(
            """
            SELECT
                COALESCE(SUM(v.quantidade), 0) AS total_itens,
                COALESCE(SUM(v.quantidade * COALESCE(p.preco_venda, p.preco, 0)), 0) AS total_faturamento
            FROM vendas v
            JOIN produtos p ON p.id = v.produto_id
            """
        )
        row = cur.fetchone()
        total_itens = row["total_itens"] or 0
        total_fat = row["total_faturamento"] or 0.0

        self.total_itens_var.set(f"{int(total_itens)} un.")
        self.total_faturamento_var.set(f"R$ {total_fat:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

        # Top produtos
        self.tree_dash.delete(*self.tree_dash.get_children())

        cur.execute(
            """
            SELECT
                p.nome,
                COALESCE(SUM(v.quantidade), 0) AS vendido,
                COALESCE(SUM(v.quantidade * COALESCE(p.preco_venda, p.preco, 0)), 0) AS faturamento
            FROM produtos p
            LEFT JOIN vendas v ON v.produto_id = p.id
            GROUP BY p.id, p.nome
            HAVING vendido > 0
            ORDER BY vendido DESC, faturamento DESC
            LIMIT 50
            """
        )

        for idx, row in enumerate(cur.fetchall(), start=1):
            self.tree_dash.insert(
                "",
                tk.END,
                values=(
                    idx,
                    row["nome"],
                    int(row["vendido"]),
                    f"{row['faturamento']:.2f}",
                ),
            )

    def _on_classificacao_change(self, event=None):
        """Preenche estoque mínimo com valor padrão da classificação."""
        c = self.classificacao_var.get()
        if c in ESTOQUE_MINIMO_PADRAO:
            self.estoque_minimo_var.set(str(ESTOQUE_MINIMO_PADRAO[c]))

    # ------------------------------------------------------------------ #
    # Utilitários de interface
    # ------------------------------------------------------------------ #
    def _novo_produto(self, limpar_selecao: bool = False):
        self.nome_var.set("")
        self.preco_compra_var.set("")
        self.preco_venda_var.set("")
        self.estoque_var.set("")
        self.classificacao_var.set("UNIDADE")
        self.estoque_minimo_var.set(str(ESTOQUE_MINIMO_PADRAO["UNIDADE"]))
        self.codigo_barras_var.set("")
        if limpar_selecao:
            self.tree.selection_remove(self.tree.selection())

    def _on_tree_select(self, event=None):
        item_sel = self.tree.selection()
        if not item_sel:
            return

        valores = self.tree.item(item_sel[0], "values")
        # (id, nome, cod_barras, preco_compra, preco_venda, classificacao, estoque, est_min, vendido, faturamento)
        self.nome_var.set(valores[1])
        self.codigo_barras_var.set(valores[2])
        self.preco_compra_var.set(str(valores[3]))
        self.preco_venda_var.set(str(valores[4]))
        self.classificacao_var.set(valores[5])
        self.estoque_var.set(str(valores[6]))
        self.estoque_minimo_var.set(str(valores[7]))

    # ------------------------------------------------------------------ #
    # Fechamento
    # ------------------------------------------------------------------ #
    def destroy(self):
        try:
            self.conn.close()
        except Exception:
            pass
        super().destroy()


def main():
    inicializar_banco()
    app = EstoqueApp()
    app.mainloop()


if __name__ == "__main__":
    main()

