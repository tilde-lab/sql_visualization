"""
This is one way to build a diagram.

The function generates DBML-code, which is fed to the input of 'dbml-renderer',
which converts to DOT and feeds it to Graphviz. As input, we receive a diagram, which is saved in the folder
'diagram_folder' in png-format.

Using this method, we cannot customize links, chart color, shape, etc. This tool is very limited.
"""
import cairosvg
import subprocess
import os
from datetime import datetime
from saver import Saver


class DBMLRenderer():
    """
    The class performs the construction of the diagram by dbml-renderer.
        It builds the dbml-code, which will then be passed to the input of the dbml-renderer.
        Unlike PlantUML Builder, the resulting diagram will show data types.
    """

    def __init__(self, db_name: str, output_path: str):
        """
        Initializes a new instance of the DBMLRenderer class.
        
        Args:
            db_name (str): The name of the database to visualize.
            output_path (str): The directory where output files will be saved.
        
        Attributes:
            name_db (str): Stores the database name.
            date_today (str): Stores the current date in YYYY-MM-DD format, used for naming output files.
            construction_stage (dict): A dictionary to store intermediate construction stage information. Initialized as empty.
            numeric_of_conn (dict): A dictionary to store numeric connection information. Initialized as empty.
            output_path (str): Stores the specified output path.
            img_name (str): The name of the image file, combining the database name and current date.
            saver (Saver): An instance of the Saver class responsible for handling saving operations to the specified output path with the generated image name.
        
        Returns:
            None
        
        This constructor sets up the necessary components for rendering a database schema diagram. It stores essential information like the database name, current date, and output path.  It also initializes an instance of the `Saver` class which will be used to save the final rendered image, ensuring that all outputs are correctly organized and accessible.
        """
        self.name_db = db_name
        self.date_today = datetime.now().date().strftime('%Y-%m-%d')
        self.construction_stage = {}
        self.numeric_of_conn = {}
        self.output_path = output_path
        self.img_name = f'{self.name_db}_{self.date_today}.jpg'
        self.saver = Saver(self.output_path, self.img_name)

    def define_column_type(self, column_types: dict, tabel: str, column: str) -> str:
        """
        Define the data type of a specific column, ensuring compatibility for schema representation.
        
                Args:
                    column_types (dict): A dictionary containing column types for each table.
                    tabel (str): The name of the table.
                    column (str): The name of the column.
        
                Returns:
                    str: The processed data type string for the specified column, with spaces and hyphens replaced by underscores.
        """
        data_for_tabel = column_types[tabel]
        type_for_column = data_for_tabel[column]
        type_for_column = type_for_column.replace(' ', '_')
        type_for_column = type_for_column.replace('-', '_')
        return type_for_column

    def calculate_number_of_links(self, communication):
        """
        Calculates the number of connections for each table in the database schema.
        
                Args:
                    communication (dict): A dictionary representing communication between tables, 
                                          where keys are table names and values are lists of connections to other tables.  
                                          Each connection is a dictionary with target table as key.
        
                Returns:
                    None: This method updates the `self.numeric_of_conn` attribute in-place.
        
                The method iterates through the provided communication data to determine 
                the number of incoming and outgoing connections for each table, effectively 
                quantifying the relationships within the database schema.  This information is crucial 
                for accurately representing these relationships visually in a diagram.
        """
        for t_f in list(communication.keys()):
            self.numeric_of_conn[t_f] = len(communication[t_f])

        for t_f in list(communication.keys()):
            if communication[t_f] != []:
                for conn in communication[t_f]:
                    self.numeric_of_conn[list(conn.keys())[0]] += 1

    def constructor_handler(
            self, tables_structure: dict, foreign_keys_for_diagram_builder: dict, primary_keys: dict,
            column_types: dict, direction_default: int
    ) -> str:
        """
        Generates DBML code representing the database schema.
        
        This method processes table structures, foreign key relationships, and primary keys to construct a DBML-formatted string 
        that can be used for rendering a visual representation of the database schema. It iterates through tables and their columns, 
        defining column types and marking primary keys accordingly.  It also defines relationships between tables based on provided 
        foreign key information, considering link direction to avoid redundancy.
        
        Args:
            tables_structure (dict): A dictionary containing table names as keys and lists of column names as values.
            foreign_keys_for_diagram_builder (dict): A dictionary representing foreign key relationships between tables.  Keys are source tables, 
                                                     and values are dictionaries mapping destination tables to a list of (source_key, dest_key) tuples.
            primary_keys (dict): A dictionary containing table names as keys and lists of primary key column names as values.
            column_types (dict): A dictionary mapping table and column names to their respective data types.
            direction_default (int):  An integer indicating the default direction for foreign key relationships.
        
        Returns:
            str: A string containing the generated DBML code.
        """
        self.calculate_number_of_links(foreign_keys_for_diagram_builder)
        dbml_code = ""
        # Creates code with information about tables structure.
        for tabel in tables_structure.keys():
            if self.numeric_of_conn[tabel] > 0:
                tabel_code = f"Table {tabel} "+"{\n"
                for column in tables_structure[tabel]:
                    column_type = self.define_column_type(column_types, tabel, column)
                    if tabel in primary_keys:
                        if column in primary_keys[tabel]:
                            tabel_code += f'{column} {column_type} [primary key]\n'
                        else:
                            tabel_code += f'{column} {column_type}\n'
                    else:
                        tabel_code += f'{column} {column_type}\n'
                tabel_code += '}\n\n'
                dbml_code += tabel_code

        # Creates code with information about connections between tables.
        for table_from in foreign_keys_for_diagram_builder.keys():
            for conn_info in foreign_keys_for_diagram_builder[table_from]:
                tabel_to = list(conn_info.keys())[0]
                key_from = conn_info[tabel_to][0]
                key_to = conn_info[tabel_to][1]

                # if direction_default = '2' is selected, then all links will be from left to right.
                if direction_default == "2":
                    direction = True
                else:
                    direction = self.block_allocation(table_from, tabel_to)
                if direction:
                    conn_code = f"Ref: {table_from}.{key_from} > {tabel_to}.{key_to}\n"
                else:
                    conn_code = f"Ref: {tabel_to}.{key_to} < {table_from}.{key_from}\n"
                if conn_code not in dbml_code:
                    dbml_code += conn_code
        return dbml_code

    def block_allocation(self, table_from: str, tabel_to) -> bool:
        """
        Determines the optimal placement order for related database table blocks during visualization.
        
        This method manages a construction stage counter for each table to ensure proper ordering 
        when rendering relationships in the schema diagram, prioritizing clarity and readability. 
        It considers the connectivity of tables to decide on the direction of relationship lines.
        
        Args:
            table_from (str): The name of the source table in the relationship.
            tabel_to (str): The name of the destination table in the relationship.
        
        Returns:
            bool:  Indicates whether the connection should be drawn from left to right 
                   (True) or right to left (False), based on table connectivity and construction stage.
        """
        if table_from not in self.construction_stage or tabel_to not in self.construction_stage:
            if table_from not in self.construction_stage and tabel_to not in self.construction_stage:
                self.construction_stage[table_from] = 1
                self.construction_stage[tabel_to] = 1
            if table_from not in self.construction_stage:
                self.construction_stage[table_from] = 1
                self.construction_stage[tabel_to] += 1
            if tabel_to not in self.construction_stage:
                self.construction_stage[tabel_to] = 1
                self.construction_stage[table_from] += 1
        else:
            self.construction_stage[table_from] += 1
            self.construction_stage[tabel_to] += 1
        # если table_from многосвязный
        if self.numeric_of_conn[table_from] > 4 and self.numeric_of_conn[tabel_to] <= 4:

            # communication will do from right to left.
            if self.numeric_of_conn[table_from] // 2 < self.construction_stage[table_from]:
                return False
            # communication will do from left to right.
            else:
                return True

            # если tabel_to многосвязный
        elif self.numeric_of_conn[tabel_to] > 4:
            # communication will do from right to left.
            if self.numeric_of_conn[tabel_to] // 2 < self.construction_stage[tabel_to]:
                return True
            # communication will do from left to right.
            else:
                return False
        else:
            return True

    def save_dbml_folder(self, dbml_code: str):
        """
        Saves the provided DBML code to a file named 'demo.dbml'.
        
        Args:
            dbml_code (str): The DBML code string to be saved.
        
        Returns:
            None
        """
        with open(r"demo.dbml", "w") as f:
            f.write(dbml_code)

    def create_diagram_handler(self) -> bool:
        """
        Executes a process to generate a visual representation of a database schema from a DBML file.
        
        The method first ensures the existence of a 'diagram_folder' for storing generated images. 
        It then invokes an external tool ('dbml-renderer') to convert the DBML file into an SVG diagram.
        Finally, it converts the SVG diagram to a JPG image with a white background and saves it to the 'diagram_folder'.
        
        Args:
            self (DBMLRenderer): An instance of the DBMLRenderer class.  The `name_db` and `date_today` attributes are used in the output filename, 
                                   and the `output_path` attribute determines if the saver should be called.
        
        Returns:
            bool: True if the diagram generation and conversion were successful, False otherwise.
        """
        answer = False
        if not os.path.exists('diagram_folder'):
            os.makedirs('diagram_folder')

        command_line = [r"dbml-renderer", "-i", "demo.dbml", "-o", "demo.svg"]
        try:
            subprocess.run(command_line)
        except:
            print("Failed to start 'dbml-renderer'.")
            return
        else:
            print("Successfully launched 'dbml-renderer'.")

        while answer == False:
            try:
                answer = cairosvg.svg2png(
                    url=r'demo.svg',
                    write_to=f'./diagram_folder/{self.name_db}_{self.date_today}.jpg', background_color="#FFFFFF"
                )
                if self.output_path:
                    self.saver.save()
            except:
                continue
        return True

    def delete_dbml_code_file(self):
        """
        Deletes the temporary DBML and SVG files generated during rendering.
        
        Args:
            self: The DBMLRenderer instance.
        
        Returns:
            None
        """
        os.remove(r'demo.dbml')
        os.remove(r'demo.svg')

    def start_handler(
            self, tables_structure, foreign_keys_for_diagram_builder, primary_keys, column_types, direction
    ):
        """
        Generates a database diagram based on the provided schema information.
        
                Args:
                    tables_structure (dict): A dictionary representing the structure of the tables in the database.
                    foreign_keys_for_diagram_builder (list): A list of foreign key relationships between tables.
                    primary_keys (list): A list of primary keys for each table.
                    column_types (dict): A dictionary mapping columns to their data types.
                    direction (str): The direction in which the diagram should be generated.
        
                Returns:
                    None: This method does not explicitly return a value. It generates and saves a diagram, 
                          and optionally deletes intermediate DBML code files.
        
                Why this method doing what it is doing:
                This method orchestrates the process of converting database schema information into a visual diagram. 
                It leverages other handlers to construct the necessary code (DBML), save it, generate the diagram itself, and clean up temporary files if successful. 
                The goal is to provide a clear representation of the database structure for better understanding and documentation.
        """
        dbml_code = self.constructor_handler(
            tables_structure, foreign_keys_for_diagram_builder, primary_keys, column_types, direction
        )
        self.save_dbml_folder(dbml_code)
        if self.create_diagram_handler():
            self.delete_dbml_code_file()


