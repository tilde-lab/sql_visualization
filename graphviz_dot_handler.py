"""
This way generates a diagram using Graphviz-only.
The file is constructed in DOT format and transferred to Graphviz.
"""
from datetime import datetime
import os
import subprocess
from saver import Saver


class Graphviz_handler():
    """
    The class performs the construction of the diagram by Graphviz.
        It builds DOT-code with which contains the markup for the diagram.
    """

    def __init__(self, db_name: str, output_path: str):
        """
        Initializes a new instance of the class.
        
        Args:
            db_name (str): The name of the database.
            output_path (str): The path to save output files.
        
        This constructor sets up the necessary components for visualizing a database schema. 
        It stores the database name and current date for tracking, initializes dictionaries to hold data during schema analysis, 
        and configures an image saver object to store the generated diagram.  
        
        Initializes the following object properties:
            name_db: Stores the database name.
            date_today: Stores the current date in YYYY-MM-DD format.
            construction_stage: A dictionary to store construction stage information.
            numeric_of_conn: A dictionary to store numeric connection information.
            output_path: Stores the output path for saving files.
            img_name:  The name of the image file, formatted as 'db_name_date.png'.
            saver: An instance of the Saver class used for saving outputs, initialized with the output path and image name.
        
        Returns:
            None
        """
        self.name_db = db_name
        self.date_today = datetime.now().date().strftime('%Y-%m-%d')
        self.construction_stage = {}
        self.numeric_of_conn = {}
        self.output_path = output_path
        self.img_name = f'{self.name_db}_{self.date_today}.png'
        self.saver = Saver(self.output_path, self.img_name)

    def dot_constructor(
            self, tables_structure: dict, foreign_keys_for_diagram_builder: dict,
            primary_keys: dict
    ) -> str:
        """
        Constructs the DOT-code representation of the database schema.
        
                Args:
                    tables_structure (dict): A dictionary containing information about the tables in the schema.
                    foreign_keys_for_diagram_builder (dict): A dictionary representing foreign key relationships between tables.
                    primary_keys (dict): A dictionary mapping table names to their primary keys.
        
                Returns:
                    str: The generated DOT-code string representing the database schema diagram.
        
                The method builds a visual representation of the database structure by defining nodes for each table and edges for foreign key relationships. 
                This allows for a clear depiction of how tables connect and relate to one another within the database.
        """
        self.calculate_number_of_links(foreign_keys_for_diagram_builder)
        dot_code = 'digraph G { \n' \
        'node[shape = none, margin = 0]\n' \
        'edge[arrowtail = none]\n'
        dot_code += self.dot_tables(tables_structure, primary_keys)
        dot_code += self.dot_links(foreign_keys_for_diagram_builder)
        dot_code += '\n}'
        return dot_code


    def dot_links(self, foreign_keys_for_diagram_builder: dict) -> str:
        """
        Generates the DOT code for representing links between tables based on foreign key relationships.
        
                Args:
                    foreign_keys_for_diagram_builder (dict): A dictionary where keys are table names and values are lists of connection information to other tables. 
                                                             Each connection info is a dict with target table as key and tuple of (from_key, to_key) as value.
        
                Returns:
                    str: A string containing the DOT code representing the links between tables.  The direction of the link is determined by the `block_allocation` method 
                         to improve diagram readability by minimizing crossing lines.
        """
        links_code = 'rankdir=LR;\n'
        for table_from in foreign_keys_for_diagram_builder.keys():
            for conn_info in foreign_keys_for_diagram_builder[table_from]:
                tabel_to = list(conn_info.keys())[0]
                key_from = conn_info[tabel_to][0]
                key_to = conn_info[tabel_to][1]
                dir = self.block_allocation(table_from, tabel_to)
                if dir:
                    conn_code = f"{table_from.title()}:{key_from} -> {tabel_to.title()}:{key_to} [dir=none];\n"
                else:
                    conn_code = f"{tabel_to.title()}:{key_to} -> {table_from.title()}:{key_from} [dir=none];\n"
                if conn_code not in links_code:
                    links_code += conn_code
        return links_code

    def dot_tables(self, tables_structure: dict, primary_keys: dict) -> str:
        """
        Generates Graphviz DOT code representing database tables and their columns.
        
                Args:
                    tables_structure (dict): A dictionary where keys are table names and values are lists of column names for each table.
                    primary_keys (dict): A dictionary where keys are table names and values are lists of primary key column names for each table.
        
                Returns:
                    str: A string containing the Graphviz DOT code for representing the tables and columns.  The generated code defines nodes for each table, with labels displaying the table name and its columns. Primary key columns are displayed in bold text within the node.
        """
        code_for_all_tabels = ""
        for table in tables_structure.keys():
            code = f'{table.title()} [label=< \n' \
            '<table border="0" cellborder="1" cellspacing="0" cellpadding="4"> \n' \
            f'<tr><td bgcolor="lightblue">{table.title()}</td></tr> \n'
            rows = ''
            columns = tables_structure[table]
            for column in columns:
                # primary keys is bold.
                if column in primary_keys[table]:
                    rows += f'<tr><td align="left" port="{column}"><b>{column}</b></td></tr>\n'
                else:
                    rows += f'<tr><td align="left" port="{column}">{column}</td></tr>\n'
            rows += '</table>\n>]\n\n'
            code += rows
            code_for_all_tabels += code

        return code_for_all_tabels

    def linear_position_distribution(self, tables_structure: dict) -> str:
        """
        Calculates a string representing the linear position distribution for tables in a graph.
        
        This method generates code to arrange table nodes into rows within the graph, 
        improving readability by organizing related tables together. The number of tables per row is dynamically adjusted based on the total number of tables.
        
        Args:
            self:  The instance of the class.
            tables_structure (dict): A dictionary representing the structure of tables. 
                              Keys are table names.
        
        Returns:
            str: A string containing the generated Graphviz code for linear position distribution, defining ranks for each row of tables.
        """
        if len(tables_structure.keys()) < 10:
            coef = 3
        elif 16 >= len(tables_structure.keys()) >= 10:
            coef = 4
        else:
            coef = 5
        code = ''
        code_for_row = '{ rank = same; '
        cnt = 1
        for table in tables_structure.keys():
            cnt += 1
            code_for_row += f'"{table.title()}"; '
            if cnt == coef:
                code_for_row += '}\n'
                code += code_for_row
                code_for_row = '{ rank = same; '
                cnt = 1
        return code

    def block_allocation(self, table_from: str, tabel_to) -> bool:
        """
        Determines the optimal placement order for related database table blocks in a visualization.
        
        Args:
            table_from (str): The name of the source table.
            tabel_to (str): The name of the destination table.
        
        Returns:
            bool: True if the connection should be drawn from left to right, False otherwise.  The return value indicates the preferred direction for visualizing the relationship between tables based on their connectivity and current placement stage.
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

    def save_dot(self, dot_code: str):
        """
        Saves the provided DOT-formatted graph description to a file named "demo.dot".
        
                Args:
                    dot_code (str): A string containing the DOT code representing the graph.
        
                Returns:
                    None
        """
        with open(r"demo.dot", "w") as f:
            f.write(dot_code)

    def diagram_bilder(self):
        """
        Generates a visual diagram of the database schema.
        
                Args:
                    None
        
                Returns:
                    None
        
                The method creates a directory 'diagram_folder' if it doesn't exist, then uses Graphviz's `dot` command to convert a '.dot' file (representing the database schema) into a PNG image. The generated image is saved in the 'diagram_folder' with a filename based on the database name and current date.  If an output path is specified, it triggers a save operation; otherwise, it simply confirms successful diagram generation. This process facilitates understanding and documenting the database structure through a graphical representation.
        """
        if not os.path.exists('diagram_folder'):
            os.makedirs('diagram_folder')

        cmd = [
            'dot', 
            '-Tpng', 
            'demo.dot', 
            '-o', 
            os.path.join("./diagram_folder", f'{self.name_db}_{self.date_today}.png')
        ]

        try:
            subprocess.run(cmd, check=True)
        except:
            print("Failed to start 'dot-renderer'.")
        else:
            if self.output_path:
                self.saver.save()
                print("Successfully launched 'dot-renderer'.")
            else:
                print("Successfully launched 'dot-renderer'.")

    def delete_dot(self):
        """
        Deletes the 'demo.dot' file.
        
        Removes the 'demo.dot' file, which stores a Graphviz DOT representation of the database schema. 
        This is useful for cleaning up temporary files after visualization or generation processes.
        
        Args:
            self:  The instance of the Graphviz_handler class.
        
        Returns:
            None
        """
        os.remove(r'demo.dot')

    def calculate_number_of_links(self, communication):
        """
        Calculates the number of connections for each table in the database schema.
        
                Args:
                    communication (dict): A dictionary representing communication between tables, 
                                          where keys are table names and values are lists of connections to other tables.  
                                          Each connection is represented as a dictionary with target table name as key.
        
                Returns:
                    None: This method updates the `self.numeric_of_conn` attribute in-place.
                          `self.numeric_of_conn` stores the number of incoming and outgoing connections for each table.
        """
        for t_f in list(communication.keys()):
            self.numeric_of_conn[t_f] = len(communication[t_f])

        for t_f in list(communication.keys()):
            if communication[t_f] != []:
                for conn in communication[t_f]:
                    self.numeric_of_conn[list(conn.keys())[0]] += 1

    def start_handler(
            self, tables_structure: dict, foreign_keys_for_diagram_builder: dict,
            primary_keys
    ):
        """
        Generates a database diagram from the provided schema information.
        
                Args:
                    tables_structure (dict): A dictionary containing the structure of each table in the database.
                    foreign_keys_for_diagram_builder (dict): A dictionary representing foreign key relationships between tables.
                    primary_keys (list): A list of primary keys for each table.
        
                Returns:
                    None: This method does not return a value; it generates and saves the diagram as a side effect.
        """
        dot_code = self.dot_constructor(
            tables_structure, foreign_keys_for_diagram_builder, primary_keys
        )
        self.save_dot(dot_code)
        self.diagram_bilder()
        self.delete_dot()

