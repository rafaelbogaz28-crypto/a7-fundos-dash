# A7 Capital - Dashboard de Cobertura de Fundos

Dashboard em Streamlit para monitorar 10 fundos imobiliarios da Carteira de Renda A7 Capital.

## Fundos cobertos

RBRY11, PCIP11, MCRE11, MCCI11, BODB11, RBRP11, XPML11, RZTR11, PVBI11, LVBI11.

## Stack

- Streamlit para UI
- SQLite para armazenamento local
- Plotly para graficos interativos
- Pandas para manipulacao de dados

## Como rodar

Requer Python 3.10 ou superior.

```bash
# 1. Criar e ativar virtualenv (recomendado)
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Windows CMD:
# .venv\Scripts\activate.bat

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Inicializar o banco com os dados de seed (carteira de abril/26)
python -m src.seed

# 4. Rodar o dashboard
streamlit run app.py
```

O dashboard abre no navegador em `http://localhost:8501`.

## Estrutura de pastas

```
a7-fundos-dash/
  app.py                  # Entrypoint do Streamlit
  requirements.txt
  README.md
  data/
    fundos.db             # SQLite (gerado apos rodar seed)
    seed_data.json        # Dados iniciais extraidos do PDF de abril/26
    raw/                  # Coloque aqui os exports do Economatica
  src/
    db.py                 # Schema SQLite e helpers
    seed.py               # Popula o banco com dados iniciais
    repo.py               # Queries reutilizaveis
    loaders/
      economatica.py      # Loader para exports do Economatica
    ui/
      overview.py         # Tela de visao geral do portfolio
      fundo_detail.py     # Tela de detalhe por ticker
```

## Ingestao de dados do Economatica

Coloque os exports em `data/raw/` e rode:

```bash
python -m src.loaders.economatica data/raw/seu_export.xlsx
```

O loader aceita os formatos mais comuns do Economatica:

- Cotacoes historicas (ticker, data, fechamento, volume)
- Dividendos (ticker, data pagamento, provento)
- Indicadores fundamentalistas

Se o seu export estiver em um formato diferente, me envie um arquivo de exemplo e eu ajusto o parser.

## Atualizacao recomendada

Execute o loader semanalmente (toda sexta a noite ou segunda de manha) para refletir novos dividendos e cotacoes.

## Proximos passos

- Scraping de fatos relevantes da FNET CVM por ticker
- Ingestao automatica de relatorios gerenciais mensais
- Comparativo vs IFIX
- Alertas de variacao atipica de preco ou DY
