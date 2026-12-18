# Anuario Mineral Brasileiro (Produção Benficiada)

## 1. Visão Geral

Este projeto implementa um pipeline de dados para o **Anuário Mineral Brasileiro**, utilizando dados públicos de produção beneficiada extraídos do portal [dados.gov.br](https://dados.gov.br), mantidos pela **Agência Nacional de Mineração (ANM)**.

O trabalho contempla:

- Modelagem dimensional em **Star Schema** (4 dimensões + 1 fato);
- Criação do banco de dados no **MySQL 8.0** (via Docker);
- Processo de **ETL** em Python (extração do CSV, transformação e carga);
- Dashboard analítico no **MS Power BI**, conectado ao MySQL via ODBC, com indicadores em DAX.

## 2. Arquitetura da Solução

```
┌─────────────────────────┐      ┌─────────────────────────┐      ┌─────────────────────────┐
│  Fonte de Dados         │      │  ETL (Python)           │      │  MySQL 8.0 (Docker)     │
│  Producao_Beneficiada   │─────▶│  pandas + PyMySQL       │─────▶│  Star Schema            │
│  (.csv, ISO-8859-1)     │      │  src/anuario_mineral_   │      │  DIM_* + FATO_*         │
│  dados.gov.br / ANM     │      │  brasileiro.py          │      │  (ODBC)                 │
└─────────────────────────┘      └─────────────────────────┘      └────────────┬────────────┘
                                                                               │
                                                                               ▼
                                                                    ┌─────────────────────────┐
                                                                    │  MS Power BI            │
                                                                    │  Dashboard + DAX        │
                                                                    └─────────────────────────┘
```

## 3. Estrutura do Repositório

```
.
├── README.md                      # Descrição geral do projeto
├── requirements.txt               # Dependências Python
├── .env.local                     # Variáveis de ambiente (credenciais e caminhos)
├── data/
│   └── Producao_Beneficiada.csv   # Dataset fonte (Anuário Mineral Brasileiro)
├── docs/
│   ├── Modelagem.sql              # DDL de criação das tabelas
│   ├── Modelagem.png              # Diagrama do modelo estrela
│   ├── AnuarioMineralBrasileiro.pbix      # Arquivo Power BI (dashboard)
│   ├── AnuarioMineralBrasileiro.pdf       # Relatório exportado
│   ├── AnuarioMineralBrasileiro - indicadores.pdf
│   └── MODELAGEM-RELATORIO.docx   # Relatório de modelagem
├── docker/
│   └── docker-compose.yml         # Provisionamento do MySQL 8.0
└── src/
    ├── anuario_mineral_brasileiro.py  # Script principal de ETL
    ├── test.py                         # Experimentos/scratch (não faz parte do ETL)
    ├── config/
    │   └── env.py                    # Carregamento de variáveis de ambiente
    ├── db/
    │   └── maneger.py                # Camada de acesso ao banco (ManegerDB)
    └── utils/
        ├── map_data.py               # Mapeamentos (UF→Estado/Região, Unidades)
        ├── map_sql.py                # Queries SQL parametrizadas
        └── transform.py              # Conversão de tipos (string→float)
```

## 4. Modelagem de Dados (Star Schema)

### 4.1 Tabelas Dimensão

| Tabela | Descrição | Chave Primária | Colunas relevantes |
|--------|-----------|----------------|--------------------|
| `DIM_CALENDAR` | Dimensão temporal (grão anual) | `COD_CALENDAR` | `DATA`, `DIA`, `MES`, `ANO` |
| `DIM_LOCALIDADE` | Unidades federativas e regiões | `COD_LOCALIDADE` | `UF`, `ESTADO`, `REGIAO` |
| `DIM_SUBSTANCIA_MINERAL` | Substâncias minerais | `COD_SUBSTANCIA_MINERAL` | `SUBSTANCIA_MINERAL`, `CLASSE_SUBSTANCIA`, `INDICACAO_CONTIDA` |
| `DIM_UNIDADE_MEDIDA` | Unidades de medida e fator de conversão para kg | `COD_UNIDADE_MEDIDA` | `UNIDADE`, `DESCRICAO`, `RELACAO_QUILO` |

Todas as dimensões possuem a coluna `DATA_INSERT TIMESTAMP DEFAULT NOW()` para rastreabilidade de carga.

### 4.2 Tabela Fato

**`FATO_PRODUTO_BENEFICIADO`** — grão: *ano × UF × substância mineral × unidade de medida*.

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `COD_PRODUTO_BENEFICIADO` | `INTEGER PK AUTO_INCREMENT` | Surrogate key da fato |
| `COD_CALENDAR` | `INTEGER FK` | Referência a `DIM_CALENDAR` |
| `COD_LOCALIDADE` | `INTEGER FK` | Referência a `DIM_LOCALIDADE` |
| `COD_SUBSTANCIA_MINERAL` | `INTEGER FK` | Referência a `DIM_SUBSTANCIA_MINERAL` |
| `COD_UNIDADE_MEDIDA` | `INTEGER FK` | Referência a `DIM_UNIDADE_MEDIDA` |
| `QUANTIDADE_PRODUCAO` | `DECIMAL(20,2)` | Quantidade produzida |
| `QUANTIDADE_CONTIDO` | `DECIMAL(20,2)` | Quantidade de conteúdo |
| `QUANTIDADE_VENDA` | `DECIMAL(20,2)` | Quantidade vendida |
| `VALOR_VENDA` | `DECIMAL(20,2)` | Valor da venda (R$) |
| `DATA_INSERT` | `TIMESTAMP DEFAULT NOW()` | Rastreabilidade de carga |

Restrições:
- Chaves estrangeiras (`FK_CALENDAR`, `FK_REGIAO`, `FK_SUBMINERAL`, `FK_UNIDADE`) garantindo integridade referencial;
- Restrição `UNIQUE_FK UNIQUE(COD_PRODUTO_BENEFICIADO, COD_CALENDAR, COD_LOCALIDADE, COD_SUBSTANCIA_MINERAL, COD_UNIDADE_MEDIDA)` — suporta o `ON DUPLICATE KEY UPDATE` na carga incremental/idempotente.

O diagrama do modelo está em `docs/Modelagem.png`.

## 5. Fonte de Dados

Arquivo: `data/Producao_Beneficiada.csv`

- Codificação: **ISO-8859-1** (latin-1);
- Separador: vírgula;
- Colunas (18):

| Coluna | Uso no ETL |
|--------|-----------|
| `Ano base` | → `DIM_CALENDAR` / FK da fato |
| `UF` | → `DIM_LOCALIDADE` / FK da fato |
| `Classe Substância` | → `DIM_SUBSTANCIA_MINERAL` |
| `Substância Mineral` | → `DIM_SUBSTANCIA_MINERAL` / FK da fato |
| `Quantidade Produção` | → `FATO` (após conversão float) |
| `Unidade de Medida - Produção` | → `DIM_UNIDADE_MEDIDA` / FK da fato |
| `Quantidade Contido` | → `FATO` (após conversão float) |
| `Unidade de Medida - Contido` | não utilizada |
| `Indicação Contido` | → `DIM_SUBSTANCIA_MINERAL` (nulos preenchidos com `"Sem Indicação Contido"`) |
| `Quantidade Venda` | → `FATO` (após conversão float) |
| `Unidade de Medida - Venda` | não utilizada |
| `Valor Venda (R$)` | → `FATO` (após conversão float) |
| Demais colunas (Consumo/Utilização, Transferência) | não utilizadas nesta versão |

## 6. Processo de ETL

Script principal: `src/anuario_mineral_brasileiro.py`

### 6.1 Fluxo

1. **Configuração** (`src/config/env.py`): carrega `.env.local` via `python-dotenv` e expõe `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, `PATH_SQL_CREATE_TABLES`, `PATH_DATASET`.
2. **Conexão**: instancia `ManegerDB` (camada em `src/db/maneger.py`, baseada em `pymysql`, `charset=utf8mb4`).
3. **Leitura**: `pandas.read_csv` com `encoding="ISO-8859-1"`, `engine="python"`.
4. **Transformação**: `converter_float` (`src/utils/transform.py`) converte strings numéricas no padrão brasileiro (`1.234,56` → `1234.56`); nulos ou vazios tornam `0.0`.
5. **Carga das dimensões** (`carregar_dimensoes`):
   - `DIM_CALENDAR`: um registro por ano distinto, com data `AAAA-01-01` (`INSERT IGNORE`);
   - `DIM_LOCALIDADE`: um registro por UF, com nome do estado e região via `MAP_US_ESTADO`/`MAP_US_REGIAO` (`src/utils/map_data.py`);
   - `DIM_UNIDADE_MEDIDA`: um registro por unidade distinta, com descrição (`MAP_SIGLA_UNIDADE`) e fator de conversão para quilo (`MAP_UNIDADE_QUILO`: `t=1000`, `kg=1`, `ct=0.0002`);
   - `DIM_SUBSTANCIA_MINERAL`: um registro por substância distinta (deduplicado em `Substância Mineral`), com `Indicação Contido` preenchido.
6. **Carga da fato** (`carregar_fato`):
   - Para cada linha do CSV, resolve as chaves substitutas consultando as dimensões (`QUERY_COD_*`);
   - Insere na fato via `INSERT_FATO_PRODUCAO_BENEFICIADA_SQL`, utilizando `ON DUPLICATE KEY UPDATE` para idempotência.

Todas as queries SQL estão centralizadas em `src/utils/map_sql.py`.

### 6.2 Camada de Banco — `ManegerDB`

`src/db/maneger.py` fornece:

| Método | Descrição |
|--------|-----------|
| `__init__(host, user, password, database, charset='utf8mb4', cursorclass=DictCursor)` | Abre conexão PyMySQL |
| `execute(sql, params=None)` | Executa comando com `commit`; em erro, faz `rollback` e imprime a mensagem |
| `query(sql, params=None, result_type='dict')` | Executa `SELECT` e retorna `fetchall()`; `result_type="values"` retorna tuplas em vez de dicionários |
| `close()` | Fecha a conexão |

### 6.3 Mapeamentos (`src/utils/map_data.py`)

- `MAP_US_ESTADO`: 27 UFs → nome do estado;
- `MAP_US_REGIAO`: 27 UFs → região (Norte, Nordeste, Centro-Oeste, Sudeste, Sul);
- `MAP_UNIDADE_QUILO`: sigla da unidade → fator de conversão para kg (`t`, `kg`, `ct`);
- `MAP_SIGLA_UNIDADE`: sigla → descrição (`tonelada`, `Quilograma`, `Quilate`).

## 7. Infraestrutura (Docker)

`docker/docker-compose.yml` provisiona:

- Imagem `mysql:8.0`, container `mysql_anuario`;
- Banco definido por `MYSQL_DATABASE` (padrão `AnuarioMineralBrasileiro`, criado automaticamente);
- Porta definida por `MYSQL_PORTS` (padrão `3306:3306`) exposta;
- Volume nomeado `mysql_anuario_data` (persistência em `/var/lib/mysql`);
- Charset `utf8mb4` / collation `utf8mb4_unicode_ci`;
- `restart: unless-stopped`.

> Credenciais: o `docker-compose.yml` lê `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE` e `MYSQL_PORTS` de variáveis de ambiente (sem valores fixos no arquivo). Use `--env-file .env.local` ao subir o compose (ver seção 8.2).

## 8. Configuração e Execução

### 8.1 Pré-requisitos

- Python 3.x (com `pandas`, `pymysql`, `python-dotenv` — ver `requirements.txt`);
- Docker e Docker Compose;
- (Para o dashboard) MS Power BI com driver ODBC MySQL.

### 8.2 Passo a passo

```bash
# 1. Subir o banco de dados
docker compose --env-file .env.local -f docker/docker-compose.yml up -d

# 2. Criar o ambiente virtual e instalar dependências
python -m venv .venv
.venv/Scripts/activate        # Windows
pip install -r requirements.txt

# 3. Criar o schema (DDL)
mysql -h localhost -u <usuario> -p AnuarioMineralBrasileiro < docs/Modelagem.sql

# 4. Executar o ETL
python src/anuario_mineral_brasileiro.py
```

As variáveis de conexão e caminhos são lidas de `.env.local` (ver seção 9).

## 9. Variáveis de Ambiente (`.env.local`)

| Variável | Exemplo | Descrição |
|----------|----------------------|-----------|
| `MYSQL_USER` | `<usuario>` | Usuário do MySQL |
| `MYSQL_ROOT_PASSWORD` | `<senha>` | Senha do MySQL |
| `MYSQL_DATABASE` | `AnuarioMineralBrasileiro` | Nome do banco |
| `MYSQL_PORTS` | `3306` | Porta do MySQL (lida, porém não usada no `ManegerDB`) |
| `MYSQL_HOST` | `localhost` | Host do MySQL |
| `PATH_SQL_CREATE_TABLES` | `docs/Modelagem.sql` | Caminho relativo ao DDL |
| `PATH_DATASET` | `data/Producao_Beneficiada.csv` | Caminho relativo ao dataset |

> Segurança: `.env.local` contém credenciais. Não deve ser versionado em repositórios públicos; recomenda-se usar valores fictícios e incluir `.env.local` em `.gitignore`.

## 10. Dashboard e Indicadores (Power BI)

O arquivo `docs/AnuarioMineralBrasileiro.pbix` consome as tabelas do MySQL 8.0 via conexão ODBC. O modelo do Power BI replica o Star Schema (relacionamentos 1:N entre dimensões e fato).

Indicadores (métricas DAX) foram construídos em torno de três eixos — **quantidade produzida**, **quantidade vendida** e **valor de venda** — e distribuídos nos seguintes cenários:

- Vendas por estado (UF);
- Produtos (substâncias minerais) que mais se destacam;
- Representação temporal das vendas;
- Quantitativo total dos parâmetros;
- Distribuição das vendas por região.

Os relatórios exportados estão em `docs/AnuarioMineralBrasileiro.pdf` e `docs/AnuarioMineralBrasileiro - indicadores.pdf`.

## 11. Decisões de Projeto e Limitações Conhecidas

| Aspecto | Decisão / Observação |
|---------|----------------------|
| Idempotência das dimensões | `DIM_CALENDAR` usa `INSERT IGNORE`; demais dimensões utilizam `INSERT` simples — reexecuções podem violar restrições `UNIQUE`. Recomenda-se padronizar com `INSERT IGNORE` ou checagem prévia. |
| Idempotência da fato | `ON DUPLICATE KEY UPDATE` apoiado na `UNIQUE_FK`; porém a `UNIQUE_FK` inclui `COD_PRODUTO_BENEFICIADO` (PK auto-incremento), o que na prática não deduplica por chaves de dimensão. Recomenda-se ajustar a restrição única para `(COD_CALENDAR, COD_LOCALIDADE, COD_SUBSTANCIA_MINERAL, COD_UNIDADE_MEDIDA)`. |
| Granularidade temporal | Grão anual (`Ano base` → `AAAA-01-01`). |
| Conversão de unidades | Fator `RELACAO_QUILO` armazenado na dimensão permite normalização de quantidades (t, kg, ct). |
| Coluna `REGIAO` | Adicionada via `ALTER TABLE` no final do DDL, após a criação de `DIM_LOCALIDADE` (a coluna é usada pelo `INSERT`). |
| Arquivo `src/test.py` | Código de experimentação, não integra o ETL. |
| Encoding | Dataset em ISO-8859-1; banco em `utf8mb4`. |
| Tipo de parâmetro na fato | O `INSERT_FATO_PRODUCAO_BENEFICIADA_SQL` usa interpolação `%d`/`%.2f` (não parametrizada); atenção a `NULL`/valores faltantes. |

## 12. Referências

- Agência Nacional de Mineração (ANM) — Anuário Mineral Brasileiro: https://www.gov.br/anm
- Portal de Dados Abertos: https://dados.gov.br
- Kimball, R.; Ross, M. — *The Data Warehouse Toolkit* (modelagem dimensional / Star Schema).
- Documentação MySQL 8.0: https://dev.mysql.com/doc/
- PyMySQL: https://pymysql.readthedocs.io/
- pandas: https://pandas.pydata.org/docs/
