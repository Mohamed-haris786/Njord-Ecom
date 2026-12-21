# PyMySQL as a drop-in replacement for mysqlclient.
# Works on Windows (no C compiler needed) and on Render (Linux).
import pymysql

pymysql.install_as_MySQLdb()
