# Arquitetura do Projeto — Anuário Mineral Brasileiro

## 1. Visão Geral da Arquitetura

```mermaid
flowchart LR
    subgraph FONTE["Fonte de Dados"]
        CSV["data/Producao_Beneficiada.csv\n(ISO-8859-1, 18 colunas)"]
        ANM["dados.gov.br / ANM"]
        ANM -->|extração manual| CSV
    end

    subgraph ETL["Pipeline ETL — Python"]
        ENV["src/config/env.py\n(.env.local via python-dotenv)"]
        MAIN["src/anuario_mineral_brasileiro.py\n(orquestração)"]
        TRF["src/utils/transform.py\nconverter_float()"]
        MAP["src/utils/map_data.py\nUF→Estado/Região, unidades"]
        SQL["src/utils/map_sql.py\nINSERT / SELECT parametrizados"]
        DB["src/db/maneger.py\nManegerDB (PyMySQL)"]
        ENV --> MAIN
        MAIN --> TRF
        MAIN --> MAP
        MAIN --> SQL
        MAIN --> DB
    end

    subgraph INFRA["Infraestrutura — Docker"]
        COMPOSE["docker/docker-compose.yml"]
        subgraph MYSQL["MySQL 8.0 — container mysql_anuario"]
            DIM["Dimensões\nDIM_CALENDAR\nDIM_LOCALIDADE\nDIM_SUBSTANCIA_MINERAL\nDIM_UNIDADE_MEDIDA"]
            FATO["Fato\nFATO_PRODUTO_BENEFICIADO"]
            VOL[(Volume\nmysql_anuario_data)]
            DIM <-->|FKs| FATO
            DIM --> VOL
            FATO --> VOL
        end
        COMPOSE -->|provisiona| MYSQL
    end

    subgraph BI["Visualização — MS Power BI"]
        ODBC["Conexão ODBC"]
        PBI["Dashboard\n(AnuarioMineralBrasileiro.pbix)"]
        DAX["Métricas DAX\nprodução • venda • valor"]
        ODBC --> PBI --> DAX
    end

    CSV -->|pandas.read_csv| MAIN
    DB -->|INSERT / SELECT| MYSQL
    MYSQL -->|ODBC| ODBC
```

## 2. Fluxo de Dados (ETL)

```mermaid
flowchart TB
    A["1. Ler .env.local\nhost, user, senha, banco, caminhos"] --> B["2. Abrir conexão\nManegerDB → MySQL"]
    B --> C["3. Ler CSV\npandas.read_csv (ISO-8859-1)"]
    C --> D["4. Transformar\nconverter_float() nas 4 colunas numéricas"]
    D --> E["5. carregar_dimensoes()"]
    E --> E1["DIM_CALENDAR\n(ano distinto → AAAA-01-01)"]
    E --> E2["DIM_LOCALIDADE\n(UF + Estado + Região)"]
    E --> E3["DIM_SUBSTANCIA_MINERAL\n(substância distinta)"]
    E --> E4["DIM_UNIDADE_MEDIDA\n(sigla + descrição + fator kg)"]
    E1 --> F["6. carregar_fato()\npor linha do CSV"]
    E2 --> F
    E3 --> F
    E4 --> F
    F --> G["Resolver códigos das dimensões\n(QUERY_COD_*)"]
    G --> H["INSERT na FATO\nON DUPLICATE KEY UPDATE"]
    H --> I["7. Dados disponíveis\npara o Power BI (ODBC)"]
```

## 3. Modelo Dimensional (Star Schema)

```mermaid
erDiagram
    DIM_CALENDAR {
        int COD_CALENDAR PK
        date DATA
        varchar DIA
        varchar MES
        int ANO
        timestamp DATA_INSERT
    }
    DIM_LOCALIDADE {
        int COD_LOCALIDADE PK
        varchar UF
        varchar ESTADO
        varchar REGIAO
        timestamp DATA_INSERT
    }
    DIM_SUBSTANCIA_MINERAL {
        int COD_SUBSTANCIA_MINERAL PK
        varchar SUBSTANCIA_MINERAL
        varchar CLASSE_SUBSTANCIA
        varchar INDICACAO_CONTIDA
        timestamp DATA_INSERT
    }
    DIM_UNIDADE_MEDIDA {
        int COD_UNIDADE_MEDIDA PK
        varchar UNIDADE
        varchar DESCRICAO
        float RELACAO_QUILO
        timestamp DATA_INSERT
    }
    FATO_PRODUTO_BENEFICIADO {
        int COD_PRODUTO_BENEFICIADO PK
        int COD_CALENDAR FK
        int COD_LOCALIDADE FK
        int COD_SUBSTANCIA_MINERAL FK
        int COD_UNIDADE_MEDIDA FK
        decimal QUANTIDADE_PRODUCAO
        decimal QUANTIDADE_CONTIDO
        decimal QUANTIDADE_VENDA
        decimal VALOR_VENDA
        timestamp DATA_INSERT
    }

    DIM_CALENDAR ||--o{ FATO_PRODUTO_BENEFICIADO : "FK_CALENDAR"
    DIM_LOCALIDADE ||--o{ FATO_PRODUTO_BENEFICIADO : "FK_REGIAO"
    DIM_SUBSTANCIA_MINERAL ||--o{ FATO_PRODUTO_BENEFICIADO : "FK_SUBMINERAL"
    DIM_UNIDADE_MEDIDA ||--o{ FATO_PRODUTO_BENEFICIADO : "FK_UNIDADE"
```

## 4. Camadas e Tecnologias

```mermaid
flowchart LR
    subgraph CAMADA1["Camada de Apresentação"]
        BI["MS Power BI\nDashboard + DAX"]
    end
    subgraph CAMADA2["Camada de Dados"]
        DW["MySQL 8.0\nStar Schema"]
    end
    subgraph CAMADA3["Camada de Integração (ETL)"]
        PY["Python\npandas + PyMySQL + python-dotenv"]
    end
    subgraph CAMADA4["Camada de Origem"]
        SRC["CSV — ANM / dados.gov.br"]
    end
    subgraph CAMADA5["Camada de Infraestrutura"]
        DK["Docker / Docker Compose"]
    end
    CAMADA4 --> CAMADA3 --> CAMADA2 --> CAMADA1
    CAMADA5 -.->|hospeda| CAMADA2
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
