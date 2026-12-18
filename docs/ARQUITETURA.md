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
    B --> C["3. Ler CSV"]
    C --> D["4. Transformação/Normalização dos Dados"]
    D --> E["5. Carregar Dimensões"]
    E --> F["6. Carregar Fato"]
    F --> G["7. Disponibilização dos dados"]
```

Dimensões carregadas no passo 5:

- `DIM_CALENDAR` — granularidade por ano;
- `DIM_LOCALIDADE` — granularidade por estado/UF;
- `DIM_SUBSTANCIA_MINERAL` — granulidaridade por substância mineral;
- `DIM_UNIDADE_MEDIDA` — granularidade por unidade de medida.

## 3. Modelo Dimensional (Star Schema)

```mermaid
flowchart TD
    DIM_CAL["DIM_CALENDAR"]
    DIM_LOC["DIM_LOCALIDADE"]
    DIM_SUB["DIM_SUBSTANCIA_MINERAL"]
    DIM_UNI["DIM_UNIDADE_MEDIDA"]
    FATO["FATO_PRODUTO_BENEFICIADO"]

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
| Integração | `src/utils/map_data.py` | De-para das dados |
| Integração | `src/utils/map_sql.py` | INSERTs e SELECTs SQL Reutilizáveis |
| Integração | `src/db/maneger.py` | Camada de acesso ao banco |
| Dados | `docs/Modelagem.sql` | DDL do Star Schema no MySQL |
| Dados | MySQL 8.0 (Docker) | Armazena dimensões e fato |
| Infraestrutura | `docker/docker-compose.yml` | Provisiona o MySQL com volume persistente |
| Apresentação | `docs/AnuarioMineralBrasileiro.pbix` | Dashboard conectado via ODBC com métricas DAX |
