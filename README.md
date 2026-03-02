Aplicativo de Controle de Estoque e Vendas (Python)
====================================================

**Objetivo:** controle simples de estoque e vendas com foco em **visualização fácil**, **interatividade** e **baixo consumo de recursos**, ideal para computadores mais antigos.

### Tecnologias

- Python 3 (recomendado 3.8 ou superior)
- Tkinter (já vem com o Python padrão)
- SQLite (banco em arquivo local `estoque.db`)

Nenhuma biblioteca externa é necessária.

### Arquivos

- `estoque_app.py` – aplicativo principal (cadastro, estoque, dashboard)
- `venda_barras.py` – venda rápida por código de barras (integrado ao estoque)
- `api_estoque.py` – servidor API para o app mobile (scanner por câmera)
- `mobile_scanner/` – página web do scanner mobile
- `estoque.db` – criado automaticamente na primeira execução

### Como executar

1. Certifique-se de ter o Python instalado.
2. Abra o `Prompt de Comando` ou `PowerShell`.
3. Vá até a pasta do aplicativo:

   ```bash
   cd "C:\Users\Gustavo Gimenez\estoque_app"
   ```

4. Execute:

   ```bash
   python estoque_app.py
   ```

   Para o app de venda por código de barras:

   ```bash
   python venda_barras.py
   ```

### Funcionalidades principais

- **Cadastro de produtos**
  - Nome do produto
  - Preço (R$)
  - Quantidade em estoque
  - Todos os campos podem ser editados depois.

- **Registro de vendas**
  - Seleciona o produto
  - Informa a quantidade vendida
  - O sistema grava a venda e baixa o estoque.

- **Tela de produtos / estoque**
  - Lista até milhares de produtos com rolagem.
  - Mostra:
    - ID
    - Nome
    - Preço
    - Estoque atual
    - Quantidade vendida
    - Faturamento por produto

- **Dashboard de vendas**
  - Total de itens vendidos (todas as vendas)
  - Faturamento total
  - Lista dos produtos mais vendidos (até 50), com:
    - Nome
    - Quantidade vendida
    - Faturamento

### Dicas de uso

- Para **editar** um produto:
  1. Clique na linha do produto na tabela.
  2. Os campos de cima (Nome, Preço, Estoque) serão preenchidos.
  3. Altere o que quiser.
  4. Clique em **“Salvar / Atualizar”**.

- Para **cadastrar novo** produto:
  1. Clique em **“Novo produto”**.
  2. Preencha Nome, Preço e Estoque.
  3. Clique em **“Salvar / Atualizar”**.

- Para **registrar venda**:
  1. Selecione o produto.
  2. Clique em **“Registrar venda...”**.
  3. Informe a quantidade.
  4. Confirme.

### Venda por código de barras

- Cadastre o **código de barras** de cada produto no aplicativo principal (campo "Cód. barras").
- Execute `venda_barras.py` para abrir a tela de venda rápida.
- O leitor de código de barras USB funciona como teclado: ao passar o produto, ele “digita” o código e Enter.
- Cada leitura registra 1 unidade vendida e dá baixa automática no estoque.
- As vendas aparecem no dashboard do aplicativo principal.

### App mobile (celular) – Scanner por câmera

Use a câmera do celular como leitor a laser:

1. Instale: `pip install flask flask-cors`
2. No PC: `python api_estoque.py`
3. O terminal mostrará o endereço (ex: `http://192.168.1.100:5000`)
4. No celular (mesma rede WiFi): abra o navegador e acesse esse endereço
5. Toque em **"Iniciar câmera"** e aponte para o código de barras
6. A venda é registrada e o estoque atualizado automaticamente

Para usar como app: no celular, use "Adicionar à tela inicial" no navegador.

### Desempenho

- Pensado para rodar bem em máquinas antigas:
  - Interface simples (Tkinter).
  - Banco local em arquivo.
  - Sem gráficos pesados nem bibliotecas grandes.

### Backup

- Para fazer backup, basta copiar o arquivo:
  - `estoque.db`

