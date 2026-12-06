import pymysql



class ManegerDB:
    """
    """
    def __init__(self,
                 host:str,
                 user:str,
                 password:str,
                 database:str,
                 charset:str = 'utf8mb4',
                 cursorclass = pymysql.cursors.DictCursor):

        self.con = self.connect(host,user,password,database,charset,cursorclass)

    def connect(self,
                host,
                user,
                password,
                database,
                charset,
                cursorclass):
        """"""
        return pymysql.connect(
                            host = host,
                            user = user,
                            password = password,
                            database = database,
                            charset = charset,
                            cursorclass = cursorclass
                  )

    def execute(self, sql:str, params=None):
        """
        """
        try:
            with self.con.cursor() as cursor:
                cursor.execute(sql, params or ())
            self.con.commit()
           #print("Comando executado com sucesso.")
        except Exception as e:
            print(f"Erro ao executar: {e}")
            self.con.rollback()

    def query(self, sql: str, params = None, result_type:str = "dict"):
        """
        """
        # Checando a entrada de result_type
        if result_type not in ("dict", "values"):
            raise Exception('Values ​​must be "dict" or "values"') from None
        
        # Definindo Cursor
        if result_type == "values":
            cursor = self.con.cursor(cursor=pymysql.cursors.Cursor)
        else: cursor = self.con.cursor()

        # Executando query e extraindo os valores
        cursor.execute(sql, params or ())
        data = cursor.fetchall()
        # fechando cursor e retornando os dados
        cursor.close()
        return data

    def close(self):
        """Fechando conexão"""
        self.con.close()
