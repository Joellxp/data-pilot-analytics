# Data Pilot

Painel de vendas em Python com assistente de IA integrado via *tool calling* (OpenRouter).  
O projeto segue o princípio de que **o Python calcula de forma determinística** e a **IA apenas orquestra as ferramentas e explica os resultados**.

## Funcionalidades

- **Pipeline ETL (`src/preprocess.py`):** limpeza de dados, padronização de `status` (`concluido` / `cancelado`), conversão de datas e tipos numéricos, cálculo de `receita` e `ano_mes`, e exportação para `data_processed/sales_clean.csv` (`;` e `,`).
- **Camada de Métricas (`src/metrics.py`):** cálculo de receita total, pedidos concluídos, ticket médio, clientes únicos, taxa de cancelamento e série mensal.
- **Painel Interativo (`src/app.py`):** desenvolvido com Streamlit e Plotly, com filtro por categoria, cartões de KPIs e gráfico de receita mensal.
- **Chat com os Dados (`src/llm.py`):** integração com o OpenRouter usando *tool calling* para consultar diretamente as funções de `src/metrics.py` e exibir as ferramentas executadas na interface.

## Estrutura do Projeto

- `data/sales.csv` — Base bruta de vendas (500 registros)
- `data_processed/sales_clean.csv` — Base limpa gerada pelo ETL
- `src/preprocess.py` — Script de limpeza e transformação
- `src/metrics.py` — Funções determinísticas de cálculo
- `src/llm.py` — Integração OpenRouter + tool calling
- `src/app.py` — Interface Streamlit (Painel + Chat)
- `assets/painel.png` — Print do painel
- `assets/chat.png` — Print do chat com ferramentas
- `.env.example` — Modelo de variáveis de ambiente
- `requirements.txt` — Dependências Python

## Dados

O arquivo `data/sales.csv` contém 500 registros com as colunas:  
`pedido_id`, `data`, `produto`, `categoria`, `cliente_id`, `cidade`, `canal`, `quantidade`, `preco_unitario`, `status`.

## Como Executar

1. Clone o repositório e entre na pasta do projeto.
2. Crie e ative o ambiente virtual:
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate
   ```
3. Instale as dependências:
   ```bash
   python -m pip install -r requirements.txt
   ```
4. Configure o arquivo `.env` na raiz (copiando o `.env.example`):
   ```env
   OPENROUTER_API_KEY=sua_chave_do_openrouter
   OPENROUTER_MODEL=openrouter/free
   ```
5. Execute o pipeline de limpeza:
   ```bash
   python src/preprocess.py
   ```
6. Inicie a aplicação:
   ```bash
   streamlit run src/app.py
   ```

## Ferramentas Disponíveis para a IA

- `resumo_metricas`: panorama geral (`receita_total`, `pedidos_concluidos`, `ticket_medio`, `clientes_unicos`, `taxa_cancelamento_pct`).
- `receita_total`: receita de pedidos concluídos.
- `ticket_medio`: receita média por pedido concluído.
- `clientes_unicos`: total de clientes distintos com pedidos concluídos.
- `taxa_cancelamento`: percentual de pedidos cancelados sobre o total.
- `receita_por_mes`: série mensal (`ano_mes` e `receita`) de pedidos concluídos.

## Evidências

### Painel
![Painel Data Pilot](assets/painel.png)

### Chat com os dados
![Chat Data Pilot](assets/chat.png)