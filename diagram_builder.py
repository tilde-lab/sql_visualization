"""
This is where the diagram is being constructed.

The PlantUML tool is used to create the diagram.
It allows the use of a simpler DSL markup language. The DSL code is input to the PlantUML executable file,
then it independently translates this code into the DOT language and sends it to Graphviz.
Graphviz independently builds a diagram based on the requirements in the code.
"""
import subprocess
from datetime import datetime
import os
from saver import Saver


class PlantUMLBilder():
    """
    The class performs data processing about db. Builds a chart based on this data.
        Its main task is to describe the code (diagram structure) in the DSL language.
    """

    def __init__(self, db_name, output_path):
        """
        Initializes a new instance of the PlantUMLBilder class.
        
        Args:
            db_name (str): The name of the database to visualize.
            output_path (str): The directory where the output image will be saved.
        
        Initializes object properties required for building and saving a PlantUML diagram 
        representing the database schema. This includes setting up paths, names, and an instance 
        of the `Saver` class to handle image storage.
        
        Attributes:
            construction_stage (dict): A dictionary used during the construction of the PlantUML code.
            date_today (str): The current date formatted as YYYY-MM-DD, used in the output filename.
            path_to_plantuml (str):  The path to the PlantUML JAR file. Defaults to "third_party/plantuml.jar".
            db_name (str): The name of the database being visualized.
            keys_to_bold (list): A list of keys that will be bolded in the output diagram.
            numeric_of_conn (dict):  A dictionary to store numeric connections between entities.
            output_path (str): The directory where the generated image will be saved.
            img_name (str): The filename for the output image, combining the database name and current date.
            saver (Saver): An instance of the Saver class responsible for saving the final image.
        
        Returns:
            None
        """
        self.construction_stage = {}
        self.date_today = datetime.now().date().strftime('%Y-%m-%d')
        self.path_to_plantuml = "third_party/plantuml.jar"
        self.db_name = db_name
        self.keys_to_bold = []
        self.numeric_of_conn = {}
        self.output_path = output_path
        self.img_name = f'{self.db_name}__{self.date_today}.png'
        self.saver = Saver(self.output_path, self.img_name)
        # bold version.
        self.colors_for_link = [r'[#f51505,bold]', r'[#877951,bold]', r'[#0057f7,bold]',
                                r'[#21a105,bold]', r'[#eb8b05,bold]', r'[#d005eb,bold]',
                                r'[#b80263,bold]', r'[#0091a1,bold]', r'[#00a173,bold]',
                                r'[#7815cf,bold]', r'[#afb500,bold]', r'[#cf6967,bold]']

    def calculate_number_of_links(self, communication):
        """
        Calculates the number of connections for each table in the database schema.
        
                Args:
                    communication (dict): A dictionary representing communication between tables, 
                                          where keys are table names and values are lists of connections to other tables.  
                                          Each connection is represented as a dictionary with target table name as key.
        
                Returns:
                    None: This method updates the `self.numeric_of_conn` attribute in-place.
        
                The method iterates through the communication data to determine how many times each table appears as a source or destination 
                in relationships, effectively counting the number of links associated with each table.  This information is crucial for 
                generating an accurate visual representation of the database schema's connections and dependencies.
        """
        for t_f in list(communication.keys()):
            self.numeric_of_conn[t_f] = len(communication[t_f])

        for t_f in list(communication.keys()):
            if communication[t_f] != []:
                for conn in communication[t_f]:
                    self.numeric_of_conn[list(conn.keys())[0]] += 1

    def constructor(
            self, tables: dict, communication: dict, keys_in_table:
        """
        Generates a PlantUML diagram representing the database schema.
        
        This method constructs a PlantUML code string based on provided table 
        definitions, relationships between tables (communication), and key information. 
        The resulting diagram visually represents the database structure, highlighting 
        tables, columns, primary keys, and foreign key relationships.
        
        Args:
            tables (dict): A dictionary where keys are table names and values are lists of column names.
            communication (dict): A dictionary representing relationships between tables. Keys are source table names, 
                                  and values are sets of tuples, each tuple containing the destination table name and a tuple 
                                  representing the foreign key relationship (source_key, destination_key).
            keys_in_table (dict): A dictionary where keys are table names and values are lists of foreign key column names.
            primary_key (dict): A dictionary where keys are table names and values are lists of primary key column names.
            direction_default (str):  Defines the default direction for relationships in the diagram ("2" for left to right).
        
        Returns:
            str: A string containing the PlantUML code representing the database schema diagram.
        """
            dict, primary_key: dict, direction_default: str
    ) -> str:
        """
        Func includes code development for plotting diagram.
        tables: dict with name of the tables, name of column.
        communication: dict with data about relationships between tables.
        keys_in_table: dict with foreign key names.
        primary_key: dict with primary key names.
        """
        tables_code = ''
        communication_code = ''
        self.calculate_number_of_links(communication)

        for t in tables.keys():
            columns = tables[t]
            columns_code = ''
            for idx, column in enumerate(columns):
                if t in primary_key:
                    # Checking that the column is a primary key. If yes: title will be bold.
                    if column in primary_key[t]:
                        if idx + 1 != len(columns):
                            columns_code += f'**{column}**\n' + '..\n'
                            continue
                        else:
                            columns_code += f'**{column}**\n'
                            continue
                # Checking that the table is in the dictionary where information about the foreign keys is stored.
                if t in keys_in_table:
                    # Checking that the column is a foreign key. If yes: title will be bold.
                    if column in keys_in_table[t]:
                        if idx + 1 != len(columns):
                            columns_code += f'**{column}**\n' + '..\n'
                        else:
                            columns_code += f'**{column}**\n'
                    else:
                        if idx + 1 != len(columns):
                            columns_code += f'{column}\n' + '..\n'
                        else:
                            columns_code += f'{column}\n'
                else:
                    if idx + 1 != len(columns):
                        columns_code += f'{column}\n' + '..\n'
                    else:
                        columns_code += f'{column}\n'
            table_code = f'class {t} << (T, transparent) >>' + '{\n' \
                                                               f'{columns_code} \n' \
                                                               '}\n'
            tables_code += table_code

        color_for_keys = self.link_color_selection(communication)
        done_tabel = []

        for table_from in communication.keys():
            for conn_inform in communication[table_from]:
                connection = ''
                conn_inform = list(conn_inform.items())[0]
                tabel_to = conn_inform[0]
                key_from_start = (conn_inform[1])[0]
                key_from_finish = (conn_inform[1])[1]

                if (table_from, key_from_start, key_from_finish, tabel_to) not in done_tabel:
                    color = color_for_keys[(table_from, key_from_start)]
                    # if direction_default = '2' is selected, then all links will be from left to right.
                    if direction_default == "2":
                        from_left_to_right = self.block_allocation_by_key(communication, table_from)
                    else:
                        from_left_to_right = self.block_allocation(table_from, tabel_to)
                    if from_left_to_right:
                        relation = \
                            f' {table_from}::{key_from_start} --{color}' \
                            f' {tabel_to}::{key_from_finish}\n'
                    else:
                        relation = \
                            f'{tabel_to}::{key_from_finish} --{color}' \
                            f' {table_from}::{key_from_start}\n'
                    if relation not in connection and relation not in communication_code:
                        connection += relation
                        communication_code += connection

        uml_code = '@startuml\n' \
                   '!define ClassFontName "Arial"\n\n' \
                   'hide circle\n'\
                   'left to right direction\n' \
                   + f'\n{tables_code}\n' \
                   + f'{communication_code}\n' \
                   + f'remove @unlinked\n' \
                     '@enduml'
        return uml_code

    def block_allocation_by_key(self, communication: dict, tabel_from: str) -> bool:
        """
        Determines the optimal arrangement of tables based on their relationships to ensure a clear and understandable diagram.
        
                Args:
                    communication (dict): A dictionary representing the relationships between tables, where keys are table names and values are lists of related tables.
                    tabel_from (str): The name of the table currently being processed.
        
                Returns:
                    bool: True if the table should be placed in the current block, False otherwise.
        """
        data_about_communication = communication[tabel_from]
        if len(data_about_communication) > 4:
            if tabel_from not in self.construction_stage:
                self.construction_stage[tabel_from] = 1
                return True
            else:
                self.construction_stage[tabel_from] += 1
                # communication will do from right to left.
                if len(data_about_communication) // 2 < self.construction_stage[tabel_from]:
                    return False
                # communication will do from left to right.
                else:
                    return True
        else:
            return True

    def together_allocation(self, communication) -> str:
        """
        code = '\n\ntogether {'
                for tabel in communication.keys():
                    if self.numeric_of_conn[tabel] == 0:
                        code += f'\nclass {tabel}'
                if code != '':
                    for tabel in communication.keys():
                        if self.numeric_of_conn[tabel] == max(self.numeric_of_conn.values()):
                            code += f'\nclass {tabel}\n'
                    code += '}\n'
                    return code
        """
        code = '\n\ntogether {'
        for tabel in communication.keys():
            if self.numeric_of_conn[tabel] == 0:
                code += f'\nclass {tabel}'
        if code != '':
            for tabel in communication.keys():
                if self.numeric_of_conn[tabel] == max(self.numeric_of_conn.values()):
                    code += f'\nclass {tabel}\n'
            code += '}\n'
            return code

    def block_allocation(self, tabel_from: str, tabel_to) -> bool:
        """
        Determines the optimal placement order for related database blocks based on their connection density and construction stage.
        
        This method analyzes the relationships between two tables (`tabel_from` and `tabel_to`) to decide whether a link should be drawn from left to right or right to left in the diagram, 
        considering the number of connections each table has and how many times they've been encountered during diagram construction. This ensures clarity and readability by preventing overlapping links.
        
        Args:
            tabel_from (str): The name of the source table.
            tabel_to (str): The name of the destination table.
        
        Returns:
            bool: True if the link should be drawn from left to right, False otherwise.
        """
        # Add stage of implemented link for tracking in next.
        if tabel_from not in self.construction_stage or tabel_to not in self.construction_stage:
            if tabel_from not in self.construction_stage and tabel_to not in self.construction_stage:
                self.construction_stage[tabel_from] = 1
                self.construction_stage[tabel_to] = 1
            if tabel_from not in self.construction_stage:
                self.construction_stage[tabel_from] = 1
                self.construction_stage[tabel_to] += 1
            if tabel_to not in self.construction_stage:
                self.construction_stage[tabel_to] = 1
                self.construction_stage[tabel_from] += 1
        else:
            self.construction_stage[tabel_from] += 1
            self.construction_stage[tabel_to] += 1

        # if 'tabel_from' have a lot of links
        if self.numeric_of_conn[tabel_from] > 2 and self.numeric_of_conn[tabel_to] <= 3:

            # communication will do from right to left.
            if self.numeric_of_conn[tabel_from] // 2 < self.construction_stage[tabel_from]:
                return False
            # communication will do from left to right.
            else:
                return True

            # if 'tabel_to' have a lot of links
        elif self.numeric_of_conn[tabel_to] > 2:
            # communication will do from right to left.
            if self.numeric_of_conn[tabel_to] // 2 < self.construction_stage[tabel_to]:
                return True
            # communication will do from left to right.
            else:
                return False
        else:
            return True

    def link_color_selection(self, communication) -> dict:
        """
        Selects colors for links representing relationships between tables in a database schema.
        
                The method assigns unique colors to each link based on available colors, ensuring visual distinction 
                while managing color reuse when the number of links exceeds the available color palette.  It maintains 
                consistency by assigning the same color to both ends of a relationship.
        
                :param communication: A dictionary representing connections between tables, where keys are 'from' table names and values are dictionaries containing 'to' table information with associated keys.
                :type communication: dict
                :return: A dictionary mapping (table, key) pairs to their assigned colors.
                :rtype: dict ((str, str): str)
        """
        colors = {}
        for tabel_from in communication:
            connects = communication[tabel_from]
            for tabel_info in connects:
                tabel_to = list(tabel_info.keys())[0]
                keys = tabel_info[tabel_to]
                if (tabel_from, keys[0]) not in colors and (tabel_to, keys[1]) not in colors:
                    color = self.colors_for_link[0]
                    colors[(tabel_from, keys[0])] = color
                    colors[(tabel_to, keys[1])] = color
                    if len(self.colors_for_link) > 1:
                        self.colors_for_link.remove(color)
                elif (tabel_from, keys[0]) not in colors and (tabel_to, keys[1]) in colors:
                    colors[(tabel_from, keys[0])] = colors[(tabel_to, keys[1])]
                elif (tabel_from, keys[0]) in colors and (tabel_to, keys[1]) not in colors:
                    colors[(tabel_to, keys[1])] = colors[(tabel_from, keys[0])]
        return colors

    def save_uml_code(self, uml_code: str, tables_structor) -> None:
        """
        Save the generated UML code to a text file, adjusting the diagram scale based on the database complexity.
        
                Args:
                    uml_code (str): The PlantUML code representing the database schema.
                    tables_structor (dict): A dictionary containing information about the tables in the database.  Used to determine the appropriate scaling factor for the UML diagram.
        
                Returns:
                    None: This method does not return a value; it saves the UML code to a file.
        
                The scale of the generated diagram is adjusted based on the number of tables in the database schema.  A smaller scale is used for more complex databases (more tables) to ensure readability, while larger scales are suitable for simpler schemas. This ensures that the diagrams remain clear and informative regardless of the size of the database.
        """
        if len(list(tables_structor.keys())) < 11:
            scale = 3
        elif 21 > len(list(tables_structor.keys())) > 10:
            scale = 2
        else:
            scale = 1
        uml_code = uml_code.replace("@startuml", f"@startuml\nscale {scale}\n")
        with open(f"{self.db_name}__{self.date_today}.txt", "w") as f:
            f.write(uml_code)

    def build_diagram(self):
        """
        Constructs a diagram representing the database schema and saves it as a PNG image.
        
        Args:
            self: An instance of the PlantUMLBilder class, containing necessary attributes 
                  like path to PlantUML executable (`path_to_plantuml`), 
                  database name (`db_name`), current date (`date_today`), 
                  and an optional saver object (`saver`).
        
        Returns:
            None. The method saves the diagram as a PNG file in the 'diagram_folder'.
        """
        if not os.path.exists('diagram_folder'):
            os.makedirs('diagram_folder')

        subprocess.call(["java", "-jar", self.path_to_plantuml,
                                 f"{self.db_name}__{self.date_today}.txt", f"-o{'diagram_folder'}", "-tpng"])
        if self.output_path:
            self.saver.save()


    def delete_uml_code_file(self):
        """
        Deletes the PlantUML code file generated for the current database schema.
        
        Args:
            self:  An instance of the PlantUMLBilder class.
        
        Returns:
            None
        """
        os.remove(f'./{self.db_name}__{self.date_today}.txt')

    def start_handler(
            self, tables_structure: dict, foreign_keys_for_diagram_builder: dict,
            keys_in_table: dict, primary_keys: dict, direction_default: str
    ):
        """
        Start building a diagram based on database schema information.
        
                Args:
                    tables_structure (dict): A dictionary containing details about each table in the database.
                    foreign_keys_for_diagram_builder (dict):  A dictionary representing foreign key relationships for diagram creation.
                    keys_in_table (dict): A dictionary detailing keys within each table.
                    primary_keys (dict): A dictionary specifying primary keys for each table.
                    direction_default (str): The default direction for relationship arrows in the diagram.
        
                Returns:
                    None
        
                This method initiates the diagram generation process by constructing the UML code, 
                saving it to a file, building the visual diagram from the code, and then cleaning up 
                the temporary UML code file. This ensures a clear representation of database relationships.
        """
        uml_code = self.constructor(
            tables_structure, foreign_keys_for_diagram_builder, keys_in_table, primary_keys, direction_default
        )
        self.save_uml_code(uml_code, tables_structure)
        self.build_diagram()
        self.delete_uml_code_file()
        print("Successfully launched 'PlantUMLBilder'.")





