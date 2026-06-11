import sys
from pathlib import Path
from typing import List, Optional
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from sqlalchemy import create_engine, inspect, text
from agent.utils.log_utils import log
from sqlalchemy.exc import SQLAlchemyError

class MySQLDataBaseManager:
    "mysql数据库管理器,负责数据库连接和基本操作"
    def __init__(self,connection_string:str):
        """初始化数据库连接
        
        Args:
            connection_string:MySQL连接字符串,格式为：
            mysql+pymysql://username:password@host:port/database
        """

        # 数据库引擎，相当于一个数据库xx＋一个执行器。可以执行数据库的各种操作
        self.engine=create_engine(connection_string,pool_size=5,pool_recycle=3600)

    #  获得数据库中的所有表名
    def get_table_names(self)->list[str]:
        try:
            # 获取数据库的映射对象
            inspector=inspect(self.engine)      # inspect：返回数据库的映射对象
            return inspector.get_table_names()
        except Exception as e:
            # 记录错误
            log.exception(e)
            # 抛出错误给大模型
            raise ValueError(f'获取表名失败:{str(e)}')
        
    def get_tables_with_comments(self)->List[dict]:
        try:
            query=text(
                """
                SELECT TABLE_NAME,TABLE_COMMENT
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA=DATABASE()
                AND TABLE_TYBE='BASE TABLE'
                ORDER BY TABLE_NAME
                """)
            with self.engine.connect() as connection:
                result = connection.execute(query)
                tables_info = [{'table_name':row[0],'table_comment':row[1]} for row in result]
                return tables_info
            
        except SQLAlchemyError as e:
            log.exception(e)
            raise ValueError(f'获取表名及描述信息失败:{str(e)}')

    def get_table_schema(self,table_names:Optional[List[str]]=None)->str:
        try:
            inspector = inspect(self.engine)
            schema_info = []

            tables_to_process = table_names if table_names else self.get_table_names()

            for table_name in tables_to_process:

                # 获取表结构
                columns = inspector.get_columns(table_name)
                # 使用get_pk_constraint 替代已弃用的get_primary_keys
                pk_constraint = inspector.get_pk_constraint(table_name)
                primary_keys = pk_constraint['constrained_columns'] if pk_constraint else []
                foreign_keys=inspector.get_foreign_keys(table_name)
                indexes = inspector.get_indexes(table_name)

                # 构建表模式描述
                table_schema = f'表名:{table_name}\n'
                table_schema += '列信息:\n'

                for column in columns:
                    # 检查该列是否在主键列表中
                    pk_indicator = '(主键)' if  column['name'] in primary_keys else ""
                    # 获取字段注释，若不存在则显示“无注解”
                    comment = column.get('comment','无注释')
                    table_schema += f"- {column['name']}:{str(column['type'])}{pk_indicator }"
        except:
            return
    

if __name__ =='__main__':
    # 配置数据库连接信息
    # DB_CONFIG={
    #     "host":"localhost",
    #     "port":"3306",
    #     "username":"root",
    #     "password":"zll123",
    #     "database":"springbootdata"
    # }
    host='localhost'
    port='3306'
    username='root'
    password='zll123'
    database='springbootdata'

    # 构建字符串链接
    connection_string=f'mysql+pymysql://{username}:{password}@{host}:{port}/{database}?charset=utf8mb4'
    manager=MySQLDataBaseManager(connection_string)
    print(manager.get_table_names())
