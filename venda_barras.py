"""
Venda por código de barras - Integrado ao controle de estoque
-------------------------------------------------------------

- Leitura de código de barras (via leitor USB ou digitação + Enter)
- Ao ler o código: busca produto, registra venda e dá baixa no estoque
- Usa o mesmo banco estoque.db do aplicativo principal

Leitores de código de barras USB funcionam como teclado: digitam o código e Enter.
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path

# Mesmo banco do aplicativo de estoque
DB_PATH = Path(__file__).with_name("estoque.db")


class VendaBarrasApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Venda por Código de Barras")
        self.geometry("500x380")
        self.minsize(450, 320)

        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row

        self._criar_widgets()
        self._focar_entrada()

    def _criar_widgets(self):
        main = ttk.Frame(self, padding=20)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main, text="Leia o código de barras do produto", font=("Segoe UI", 12)).pack(pady=(0, 10))

        # Campo principal - recebe o código (scanner ou digitação)
        frame_entrada = ttk.Frame(main)
        frame_entrada.pack(fill=tk.X, pady=10)

        self.entrada_var = tk.StringVar()
        self.entrada = ttk.Entry(
            frame_entrada,
            textvariable=self.entrada_var,
            font=("Consolas", 16),
            width=30,
        )
        self.entrada.pack(fill=tk.X, ipady=8, ipadx=8)
        self.entrada.bind("<Return>", self._ao_ler_codigo)
        self.entrada.bind("<KP_Enter>", self._ao_ler_codigo)  # Enter do teclado numérico

        ttk.Label(main, text="(ou digite e pressione Enter)", foreground="gray").pack(pady=(2, 0))

        # Área de resultado da última venda
        self.frame_resultado = ttk.LabelFrame(main, text="Última venda")
        self.frame_resultado.pack(fill=tk.X, pady=15)

        self.resultado_var = tk.StringVar(value="Aguardando leitura...")
        self.label_resultado = ttk.Label(
            self.frame_resultado,
            textvariable=self.resultado_var,
            font=("Segoe UI", 11),
            wraplength=420,
        )
        self.label_resultado.pack(pady=10, padx=10, fill=tk.X)

        # Lista das últimas vendas da sessão
        ttk.Label(main, text="Vendas desta sessão:", font=("Segoe UI", 10)).pack(anchor="w", pady=(15, 5))

        colunas = ("produto", "qtd", "total")
        self.tree = ttk.Treeview(main, columns=colunas, show="headings", height=6, selectmode="none")
        self.tree.heading("produto", text="Produto")
        self.tree.column("produto", width=260)
        self.tree.heading("qtd", text="Qtd")
        self.tree.column("qtd", width=50)
        self.tree.heading("total", text="Total (R$)")
        self.tree.column("total", width=90)
        self.tree.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Totais da sessão
        self.total_sessao_var = tk.StringVar(value="Total da sessão: R$ 0,00")
        ttk.Label(main, textvariable=self.total_sessao_var, font=("Segoe UI", 11, "bold")).pack(anchor="e")

        self._total_sessao = 0.0
        self._vendas_sessao = []

    def _focar_entrada(self):
        self.entrada.focus_set()

    def _ao_ler_codigo(self, event=None):
        codigo = self.entrada_var.get().strip()
        self.entrada_var.set("")
        self.entrada.focus_set()

        if not codigo:
            return "break"

        self._processar_venda(codigo)
        return "break"

    def _processar_venda(self, codigo_barras: str):
        """Busca produto pelo código de barras, registra venda e dá baixa no estoque."""
        cur = self.conn.cursor()

        # Busca por codigo_barras exato ou sem espaços
        codigo_limpo = codigo_barras.strip()
        cur.execute(
            "SELECT id, nome, preco_venda, preco, estoque FROM produtos WHERE TRIM(codigo_barras) = ?",
            (codigo_limpo,),
        )
        row = cur.fetchone()

        if not row:
            # Tenta também por codigo_barras contendo o valor (caso tenha espaços no banco)
            cur.execute(
                "SELECT id, nome, preco_venda, preco, estoque FROM produtos WHERE REPLACE(codigo_barras, ' ', '') = ?",
                (codigo_limpo.replace(" ", ""),),
            )
            row = cur.fetchone()

        if not row:
            self.resultado_var.set(f"Produto não encontrado para o código: {codigo_barras}")
            messagebox.showwarning("Produto não encontrado", f"Nenhum produto cadastrado com o código:\n{codigo_barras}")
            return

        prod_id = row["id"]
        nome = row["nome"]
        preco = row["preco_venda"] if row["preco_venda"] is not None and row["preco_venda"] > 0 else row["preco"] or 0
        estoque = row["estoque"] or 0
        qtd = 1

        if estoque < qtd:
            if not messagebox.askyesno(
                "Estoque insuficiente",
                f"Estoque atual: {estoque} un.\nDeseja registrar a venda mesmo assim?",
            ):
                self.resultado_var.set(f"Venda cancelada - Estoque insuficiente: {nome}")
                return

        # Registra venda
        data_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "INSERT INTO vendas (produto_id, quantidade, data) VALUES (?, ?, ?)",
            (prod_id, qtd, data_str),
        )

        # Baixa no estoque
        cur.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (qtd, prod_id))

        self.conn.commit()

        total_item = qtd * preco
        self._total_sessao += total_item
        self._vendas_sessao.append((nome, qtd, total_item))

        # Atualiza interface
        self.resultado_var.set(f"Venda registrada: {nome} | 1 un. x R$ {preco:.2f} = R$ {total_item:.2f}")
        self.tree.insert("", 0, values=(nome, qtd, f"{total_item:.2f}"))
        self._atualizar_total_sessao()

        self.entrada.focus_set()

    def _atualizar_total_sessao(self):
        valor = f"R$ {self._total_sessao:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        self.total_sessao_var.set(f"Total da sessão: {valor}")

    def destroy(self):
        try:
            self.conn.close()
        except Exception:
            pass
        super().destroy()


def main():
    app = VendaBarrasApp()
    app.mainloop()


if __name__ == "__main__":
    main()
