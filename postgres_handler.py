import pg8000
from pg8000 import Error
from typing import Dict
from eralchemy import render_er
import os
from datetime import datetime
from saver import Saver


class PostgreSQL_handler():
    """
    The class gets the necessary information about the database.
        It stores information about tabel names, tabel structures, foreign keys and relationships.
    """

    def __init__(self, host, port, user, password, db_name, schema_name):
        """
        Initializes a new instance of the class.
        
        Establishes a connection to a PostgreSQL database and initializes attributes 
        to store schema metadata, enabling subsequent analysis and visualization.
        
        Args:
            host (str): The hostname or IP address of the PostgreSQL server.
            port (int): The port number on which the PostgreSQL server is listening.
            user (str): The username for connecting to the database.
            password (str): The password for connecting to the database.
            db_name (str): The name of the database to connect to.
            schema_name (str): The name of the schema within the database.
        
        Returns:
            None
        
        Initializes the following class fields:
            self.conn: The pg8000 connection object, used for interacting with the database.
            self.connection: Alias for self.conn, representing the database connection.
            self.schema: The name of the schema being analyzed.
            self.tables: A list to store the names of tables in the schema.
            self.tables_structure: A dictionary to store table structures (column details).
            self.foreign_keys: A dictionary to store foreign key information.
            self.primary_keys: A dictionary to store primary key information.
            self.keys_in_table: A dictionary to store keys associated with each table.
            self.number_of_keys: A dictionary to store the number of keys in each table.
            self.column_types: A dictionary to store column types for each table.
        """
        try:
            self.conn = self.connection = pg8000.connect(
                database=db_name, user=user, password=password, host=host, port=port
            )
        except Error as e:
            print(f"{e}")

        self.schema = schema_name
        self.tables = []
        self.tables_structure = {}
        self.connection = None
        self.foreign_keys = {}
        self.primary_keys = {}
        self.keys_in_table = {}
        self.number_of_keys = {}
        self.column_types = {}

    def check_schema_names(self):
        """
        Checks for the existence of a specified schema within the database.
        
                Args:
                    self:  An instance of the PostgreSQL_handler class, containing the database connection.
        
                Returns:
                    bool: True if the schema exists in the database, False otherwise. 
        
                The method retrieves all non-system schemas from the `information_schema.schemata` table and checks if the desired schema name is present within that list. This ensures that operations are performed on a valid and accessible schema.
        """
        try:
            cursor = self.conn.cursor()
        except:
            print(f'Error connecting to the database, please check your personal data.')
            return False
        else:
            cursor.execute("SELECT schema_name \
                            FROM information_schema.schemata \
                            WHERE schema_name NOT LIKE 'pg_%' AND schema_name != 'information_schema';")
            schemas = [table[0] for table in cursor.fetchall()]
            if self.schema in schemas:
                return True
            else:
                print(f'The selected schema does not exist.')
                return False

    def get_tabel_names(self) -> bool:
        """
        Retrieves a list of table names from the database schema.
        
        Args:
            self: An instance of the PostgreSQL_handler class, 
                  containing the database connection and schema information.
        
        Returns:
            bool: True if table names were successfully retrieved and stored, 
                  False otherwise (e.g., no tables found in the specified schema).
        """

        cursor = self.conn.cursor()

        # Ignore virtual tables (view).
        cursor.execute(f"SELECT table_name FROM information_schema.tables WHERE table_schema = '{self.schema}' " 
                       f"AND table_type = 'BASE TABLE';")
        tables = [table[0] for table in cursor.fetchall()]
        if tables != []:
            [self.tables.append(table) for table in tables]
            print('Table name received successfully.')
            return True
        else:
            print('Attention! In db not tables.')
            return False

    def get_info_about_tables(self) -> bool:
        """
        Retrieves column information for each table in the database.
        
                Args:
                    self: An instance of the PostgreSQL_handler class, 
                          containing a database connection and a list of tables.
        
                Returns:
                    bool: True if column data was successfully retrieved for at least one table, 
                          False otherwise.  Prints messages to the console indicating success or failure.
        """
        cursor = self.conn.cursor()
        for table in self.tables:
            cursor.execute(f"SELECT column_name FROM information_schema.columns WHERE table_name = '{table}';")
            columns = [column[0] for column in cursor.fetchall()]
            self.tables_structure[table] = columns
        cursor.close()
        if self.tables_structure != {}:
            print('Table column data has been successfully retrieved.')
            return True
        else:
            print('In tables not columns at all.')
            return False

    def get_info_about_foreign_keys(self):
        """
        Retrieves information about foreign key constraints within the database schema.
        
        This method queries the PostgreSQL system catalogs to identify all foreign key relationships, 
        including the referencing and referenced tables and columns. This data is crucial for 
        understanding how tables relate to each other and ensuring data integrity.
        
        Args:
            self:  An instance of the PostgreSQL_handler class with an established database connection (self.conn).
        
        Returns:
            None. The foreign key information is stored in the `self.connection` attribute as a list of tuples, 
                   where each tuple represents a foreign key constraint. Prints success or no-key messages to console.
        """
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT 
            tc.table_name AS TABLE_NAME, 
            kcu.column_name AS COLUMN_NAME, 
            tc.constraint_name AS CONSTRAINT_NAME, 
            ccu.table_name AS REFERENCED_TABLE_NAME, 
            ccu.column_name AS REFERENCED_COLUMN_NAME 
            FROM 
            information_schema.table_constraints tc 
            JOIN 
            information_schema.key_column_usage kcu 
            ON tc.constraint_name = kcu.constraint_name 
            AND tc.table_schema = kcu.table_schema 
            JOIN 
            information_schema.constraint_column_usage ccu 
            ON ccu.constraint_name = tc.constraint_name 
            AND ccu.table_schema = tc.table_schema 
            WHERE 
            tc.constraint_type = 'FOREIGN KEY';
        """)

        results = cursor.fetchall()

        if results and results != []:
            keys = []
            for el in results:
                if el not in keys:
                    keys.append(el)
            self.connection = keys
            print(f'Keys received successfully. Number of connections established: {len(self.connection)}.')
        else:
            print('All tables in the database do not have foreign keys.')
        cursor.close()

    def get_info_about_primary_keys(self):
        """
        Retrieves primary key information for each table in the schema.
        
        This method examines each table within the defined schema to identify its primary key columns. 
        It queries the PostgreSQL database system tables to locate these keys and stores them for later use, 
        such as generating a visual representation of the database structure.
        
        Args:
            self: The instance of the `PostgreSQL_handler` class.
        
        Attributes:
            self.primary_keys (dict): A dictionary where keys are table names and values are lists of 
                primary key column names for that table.  Populated with primary key information during execution.
        
        Returns:
            None
        """
        cursor = self.conn.cursor()
        for tabel in self.tables:
            # a.attname - name of columns, pg_index - system table;
            # Join two tables: pg_attribute and pg_attribute, by attrelid (identifier).
            cursor.execute(f"""
                SELECT a.attname
                FROM pg_index i
                JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
                WHERE i.indrelid = '"{self.schema}"."{tabel}"'::regclass AND i.indisprimary;
            """)

            results = cursor.fetchall()

            if results != []:
                primary_keys = [i[0] for i in results]
                self.primary_keys[tabel] = primary_keys

        if self.primary_keys == {}:
            print('Tables do not have primary keys.')

    def data_preparation(self):
        """
        Processes relationships between tables to build a comprehensive understanding of the database schema. 
        It identifies foreign key connections and stores them in `self.foreign_keys`, associating each table with its related tables and corresponding keys.
        Additionally, it tracks all unique keys present within each table in `self.keys_in_table` and counts the number of keys per table storing results in `self.number_of_keys`.
        
        Args:
            self (PostgreSQL_handler):  An instance of the PostgreSQL_handler class.
        
        Returns:
            None: This method modifies internal attributes (`self.foreign_keys`, `self.keys_in_table`, and `self.number_of_keys`) 
                  but does not return any value directly.
        """
        for table in self.tables:
            connection_from_tabel = []
            if self.connection:
                for relation in self.connection:
                    if relation[0] == table:
                        connection_from_tabel.append({relation[3]: [relation[1], relation[4]]})
                self.foreign_keys[table] = connection_from_tabel

                for relation in self.connection:
                    first_table = relation[0]
                    first_key = relation[1]
                    second_table = relation[3]
                    second_key = relation[4]
                    if first_table in self.keys_in_table:
                        if first_key not in self.keys_in_table[first_table]:
                            self.keys_in_table[first_table].append(first_key)
                    else:
                        self.keys_in_table[first_table] = [first_key]
                    if second_table in self.keys_in_table:
                        if second_key not in self.keys_in_table[second_table]:
                            self.keys_in_table[second_table].append(second_key)
                    else:
                        self.keys_in_table[second_table] = [second_key]

                for table in list(self.keys_in_table.items()):
                    self.number_of_keys[table[0]] = len(table[1])

    def get_column_types(self):
        """
        Retrieves the data types of columns for each table in the database.
        
        Args:
            self:  An instance of the PostgreSQL_handler class, 
                   containing a database connection (`conn`) and a list of tables (`tables`).
        
        Returns:
            None. The column types are stored as a dictionary within the `self.column_types` attribute.
                    The structure is {table_name: {column_name: data_type}}.
        """
        cursor = self.conn.cursor()
        for tabel in self.tables:
            cursor.execute(f" \
                SELECT column_name, data_type \
                FROM information_schema.columns \
                WHERE table_name = '{tabel}' \
            ")
            results = cursor.fetchall()
            tabel_data = {}
            if results != []:
                for column_data in results:
                    column = column_data[0]
                    type_c = column_data[1]
                    tabel_data[column] = type_c
                self.column_types[tabel] = tabel_data

    def start_handler(self) -> Dict:
        """
        Starts the process of extracting and organizing database schema information.
        
                This method orchestrates a series of steps to gather details about tables, columns, data types, 
                primary keys, and foreign key relationships within the connected PostgreSQL database.  
                It ensures that schema names are valid before proceeding with data retrieval and preparation.
        
                Args:
                    None
        
                Returns:
                    A tuple containing dictionaries representing:
                        - tables_structure (Dict): Structure of each table in the database.
                        - foreign_keys (Dict): Relationships between tables based on foreign keys.
                        - keys_in_table (Dict): Keys present in each table.
                        - number_of_keys (Dict): Number of keys for each table, sorted in descending order.
                        - primary_keys (Dict): Primary key information for each table.
                        - column_types (Dict): Data types of columns in each table.
                    Returns False if schema check fails or no tables are found.
        """
        if self.check_schema_names():
            answer = self.get_tabel_names()
            if answer:
                get_columns = self.get_info_about_tables()
                if get_columns:
                    self.get_column_types()
                    self.get_info_about_foreign_keys()
                    self.get_info_about_primary_keys()
                    self.data_preparation()
                    return self.tables_structure, \
                        self.foreign_keys, \
                        self.keys_in_table, \
                        dict(sorted(self.number_of_keys.items(), key=lambda item: item[1], reverse=True)), \
                        self.primary_keys, \
                        self.column_types
            else:
                return False
        else:
            return False


class ERAlchemyHandler():
    """
    Class performs building diagram by 'ERAlchemy'.
        It accesses an existing table by path and builds a diagram.
        Unlike other methods, it does not need to provide ready-made data.
    """

    def __init__(self, db_name: str, user_name: str, password: str, host: str, output_path: str):
        """
        Initializes a new instance of the ERAlchemyHandler class.
        
        Args:
            db_name (str): The name of the database to connect to.
            user_name (str): The username for authenticating with the database.
            password (str): The password for authenticating with the database.
            host (str): The host address or URL of the database server.
            output_path (str): The directory where generated images will be saved.
        
        Initializes class attributes to store connection details, 
        the current date, and prepares an image saver instance for 
        storing visualizations of the database schema.  The image name is 
        constructed using the database name and current date to ensure unique filenames.
        
        Returns:
            None
        """
        self.name_db = db_name
        self.user_name = user_name
        self.password = password
        self.host = host
        self.date_today = datetime.now().date().strftime('%Y-%m-%d')
        self.output_path = output_path
        self.img_name = f'{self.name_db}_{self.date_today}_.png'
        self.saver = Saver(self.output_path, self.img_name)

    def start_handler(self):
        """
        Generates an entity-relationship diagram for a PostgreSQL database.
        
        This method establishes a connection to the specified PostgreSQL database, 
        renders its schema as an ER diagram, and saves the diagram as a PNG image. 
        It ensures the necessary directory exists before saving and provides feedback on success or failure.
        
        Args:
            self (ERAlchemyHandler): The instance of the class containing database connection details.
        
        Returns:
            None
        """
        if not os.path.exists('diagram_folder'):
            os.makedirs('diagram_folder')

        url = f'postgresql://{self.user_name}:{self.password}@{self.host}/{self.name_db}'
        output_path = f'./diagram_folder/{self.name_db}_{self.date_today}_.png'
        try:
            render_er(url, output_path)
        except:
            print(r"Failed launched 'ERAlchemy'.")
        else:
            print(r"Successfully launched 'ERAlchemy'.")
        if self.output_path:
            self.saver.save()
