import pandas as pd

from db.maneger import ManegerDB
from utils.transform import converter_float

from config.env import (
    MYSQL_ROOT_PASSWORD,
    MYSQL_USER,
    MYSQL_HOST,
    MYSQL_DATABASE,
    PATH_SQL_CREATE_TABLES,
    PATH_DATASET
)
from utils.map_data import (
	MAP_SIGLA_UNIDADE,
	MAP_UNIDADE_QUILO,
	MAP_US_ESTADO,
	MAP_US_REGIAO
)
from utils.map_sql import (
	INSERT_DIM_CALENDAR_STR,
	INSERT_DIM_LOCALIDADE_STR,
	INSERT_DIM_SUBSTANCIA_MINERAL_STR,
	INSERT_DIM_UNIDADE_MEDIDA_STR,
	INSERT_FATO_PRODUCAO_BENEFICIADA_SQL,
    QUERY_COD_CALENDAR_STR,
    QUERY_COD_LOCALIDADE_STR,
    QUERY_COD_SUBSTANCIA_MINERAL,
    QUERY_COD_UNIDADE_MEDIDA
)

# Instanciando Conexão com o banco
connection = ManegerDB(
    MYSQL_HOST,
    MYSQL_USER,
    MYSQL_ROOT_PASSWORD,
    MYSQL_DATABASE
)

#funcao para carregar dados para as tabelas dimensões
def carregar_dimensoes(df_base):
    # Inserindo dados na tabela calendar
    for ano in df_base['Ano base'].unique():
        data = str(ano)+'-01-01'
        data = pd.to_datetime(data)

        connection.execute(INSERT_DIM_CALENDAR_STR, (data, data.day, data.month, data.year))

    # Inserindo dados na tabela regiap
    for uf in df_base['UF'].unique():
        connection.execute(INSERT_DIM_LOCALIDADE_STR, (uf, MAP_US_ESTADO[uf], MAP_US_REGIAO[uf]))

    # Inserindo dados na tabela unidade_medida
    for und in df_base['Unidade de Medida - Produção'].unique():
        connection.execute(INSERT_DIM_UNIDADE_MEDIDA_STR, (und, MAP_SIGLA_UNIDADE[und], MAP_UNIDADE_QUILO[und]))

    # Inserindo dados na tabela substancia Mineral
    substancia = pd.DataFrame(df_base, columns = ['Substância Mineral', 'Classe Substância', 'Indicação Contido'])
    substancia = substancia.drop_duplicates('Substância Mineral')
    substancia["Indicação Contido"] = substancia["Indicação Contido"].fillna("Sem Indicação Contido")
	
    for row in substancia.values:
        connection.execute(INSERT_DIM_SUBSTANCIA_MINERAL_STR, tuple(row))
          
#funcao para carregar dados para a tabela fato
def carregar_fato(df_base):
    for i in range(len(df_base)):
        # carregando id calendar
        calendar = connection.query(QUERY_COD_CALENDAR_STR, (df_base["Ano base"][i]), "values")[0]

        # carregando id regiao
        regiao = connection.query(QUERY_COD_LOCALIDADE_STR, (df_base['UF'][i]), "values")[0]

        # carrergando id Substancia mineral
        substancia = connection.query(QUERY_COD_SUBSTANCIA_MINERAL, (df_base['Substância Mineral'][i]), "values")[0]

        # carregando id unidade de medida
        unidade = connection.query(QUERY_COD_UNIDADE_MEDIDA, (df_base['Unidade de Medida - Produção'][i]), "values")[0]

        #inserindo dados na tabela fato
        dados = INSERT_FATO_PRODUCAO_BENEFICIADA_SQL%(calendar[0], regiao[0], substancia[0], unidade[0], df_base["Quantidade Produção"][i], df_base["Quantidade Contido"][i], df_base["Quantidade Venda"][i], df_base["Valor Venda (R$)"][i])
        connection.execute(dados)

if __name__ == '__main__':
    from pathlib import Path

    # Buscando caminho do arquivo
    base_dir = Path(__file__).parent.parent  # Sobe 2 níveis
    sql_file = base_dir / PATH_SQL_CREATE_TABLES
    dataset_file = base_dir / PATH_DATASET

    # Trazendo o arquivo para um dataframe pandas
    df_base = pd.read_csv(dataset_file, encoding = "ISO-8859-1", sep=',', engine = 'python')

    # Realizando conversões de colunas com valores reais
    df_base["Quantidade Produção"] = df_base["Quantidade Produção"].apply(converter_float)
    df_base["Quantidade Contido"] = df_base["Quantidade Contido"].apply(converter_float)
    df_base["Quantidade Venda"] = df_base["Quantidade Venda"].apply(converter_float)
    df_base["Valor Venda (R$)"] = df_base["Valor Venda (R$)"].apply(converter_float)

    # Populando tabelas
    carregar_dimensoes(df_base)
    carregar_fato(df_base)
