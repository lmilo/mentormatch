import pymysql

# Usamos PyMySQL como driver para evitar compilar mysqlclient (gcc + headers nativos).
# La base de datos sigue siendo MySQL 8; solo cambia el cliente de Python.
pymysql.install_as_MySQLdb()
