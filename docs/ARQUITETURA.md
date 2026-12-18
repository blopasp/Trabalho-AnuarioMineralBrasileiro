# Arquitetura do Projeto — Anuário Mineral Brasileiro

## 1. Visão Geral da Arquitetura

```mermaid
flowchart TD
    CSV["CSV<br/>dados.gov.br / ANM"]
    PY["ETL Python<br/>pandas + PyMySQL"]
    DW[("MySQL 8.0 — Docker<br/>4 Dimensões + 1 Fato")]
    PBI["Power BI<br/>ODBC + DAX"]

    CSV -->|read_csv| PY
    PY -->|INSERT / SELECT| DW
    DW -->|consulta| PBI
```

## 2. Fluxo de Dados (ETL)

```mermaid
flowchart TD
    A["1. Ler .env.local"] --> B["2. Conectar ao MySQL"]
    B --> C["3. Ler CSV (ISO-8859-1)"]
    C --> D["4. converter_float()"]
    D --> E["5. Carregar dimensões"]
    E --> F["6. Carregar fato"]
    F --> G["7. Dados prontos p/ Power BI"]
```

Dimensões carregadas no passo 5:

- `DIM_CALENDAR` — um registro por ano distinto;
- `DIM_LOCALIDADE` — um registro por UF (estado + região);
- `DIM_SUBSTANCIA_MINERAL` — um registro por substância mineral;
- `DIM_UNIDADE_MEDIDA` — um registro por unidade (descrição + fator kg).

## 3. Modelo Dimensional (Star Schema)

```mermaid
flowchart TD
    DIM_CAL["DIM_CALENDAR<br/>COD · DATA · ANO"]
    DIM_LOC["DIM_LOCALIDADE<br/>COD · UF · ESTADO · REGIAO"]
    DIM_SUB["DIM_SUBSTANCIA_MINERAL<br/>COD · SUBSTANCIA · CLASSE"]
    DIM_UNI["DIM_UNIDADE_MEDIDA<br/>COD · UNIDADE · RELACAO_QUILO"]
    FATO["FATO_PRODUTO_BENEFICIADO<br/>4 FKs + 4 medidas"]

    DIM_CAL -->|FK_CALENDAR| FATO
    DIM_LOC -->|FK_REGIAO| FATO
    DIM_SUB -->|FK_SUBMINERAL| FATO
    DIM_UNI -->|FK_UNIDADE| FATO
```

Medidas da tabela fato: `QUANTIDADE_PRODUCAO`, `QUANTIDADE_CONTIDO`, `QUANTIDADE_VENDA`, `VALOR_VENDA`.

## 4. Camadas e Tecnologias

```mermaid
flowchart TD
    ORIGEM["Origem<br/>CSV — ANM"]
    ETL["Integração<br/>ETL Python"]
    DADOS["Dados<br/>MySQL 8.0"]
    BI["Apresentação<br/>Power BI"]
    INFRA["Infraestrutura<br/>Docker"]

    ORIGEM --> ETL
    ETL --> DADOS
    DADOS --> BI
    INFRA -.->|hospeda| DADOS
```

## 5. Descrição dos Componentes

| Camada | Componente | Responsabilidade |
|--------|-----------|------------------|
| Origem | `data/Producao_Beneficiada.csv` | Dados brutos extraídos do portal dados.gov.br (ANM) |
| Integração | `src/anuario_mineral_brasileiro.py` | Orquestra leitura, transformação e carga |
| Integração | `src/config/env.py` | Carrega variáveis de ambiente do `.env.local` |
| Integração | `src/utils/transform.py` | Converte valores no padrão brasileiro para `float` |
| Integração | `src/utils/map_data.py` | Mapeia UF→Estado/Região e unidades de medida |
| Integração | `src/utils/map_sql.py` | Centraliza INSERTs e SELECTs SQL |
| Integração | `src/db/maneger.py` | Camada de acesso ao banco (conexão, `execute`, `query`) |
| Dados | `docs/Modelagem.sql` | DDL do Star Schema no MySQL |
| Dados | MySQL 8.0 (Docker) | Armazena dimensões e fato |
| Infraestrutura | `docker/docker-compose.yml` | Provisiona o MySQL com volume persistente |
| Apresentação | `docs/AnuarioMineralBrasileiro.pbix` | Dashboard conectado via ODBC com métricas DAX |
