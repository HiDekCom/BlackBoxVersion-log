import psycopg2
import unicodedata

def to_ascii_digits(value) -> str:
        """แปลงตัวเลขทุกสคริปต์ (ไทย/Arabic-Indic/เปอร์เซีย ฯลฯ) → '0'-'9'"""
        if value is None:
            return ""
        s = str(value)
        out = []
        for ch in s:
            try:
                out.append(str(unicodedata.digit(ch)))  # เช่น '๕' → '5'
            except Exception:
                out.append(ch)
        return "".join(out)

class PostgreSQLDB:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(PostgreSQLDB, cls).__new__(cls)
        return cls._instance

    def __init__(self, dbname=None, user=None, password=None, host=None, port=None):
        # Reinitialize the connection if a new connection is requested
        if not hasattr(self, 'conn') or (dbname and host):
            if hasattr(self, 'conn'):
                self.close()  # Close the existing connection if it exists
            self.conn = psycopg2.connect(dbname=dbname, user=user, password=password, host=host, port=port)
            self.cursor = self.conn.cursor()

    ## set PostgreSQLDB a instance for approval of login page
    def check_connect(self):
        try:
            if self.cursor:
                print("the cursor has been create",self.conn.get_dsn_parameters())
                return True
            else:
                return False
        except Exception as e:
            print(f"Connection error: {e}")
            return False

    def get_table(self,query_command:str):
        if self.cursor:
            self.cursor.execute(query_command)
            result = self.cursor.fetchall()
            return result
        else :
            print("cound not find a cursor , please check the that connect_db method is working")

    def close(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
            self._instance = None