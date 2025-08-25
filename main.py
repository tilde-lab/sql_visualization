"""
This visualizer is CLI-only. Type in the project directory to run:

$ python main.py --host HOST --port PORT --user USER --password PASSWORD
--db_name DB_NAME --schema_name SCHEMA_NAME --engine ENGINE --direction DIRECTION --output_path PATH

"""
import argparse
from diagram_builder import PlantUMLBilder
from postgres_handler import ERAlchemyHandler, PostgreSQL_handler
from dbml_renderer_handler import DBMLRenderer
from graphviz_dot_handler import Graphviz_handler


def main(host, port, user, password, db_name, schema_name, engine=None, direction='1', output_path=None):
    """
    Retrieves database schema information and generates visual diagrams representing the database structure.
    
    This method connects to a PostgreSQL database, extracts its schema details (tables, columns, relationships), 
    and then utilizes different rendering engines to produce diagrams in formats like PlantUML, Graphviz DOT, DBML, or ERAlchemy. 
    These diagrams help understand and document the database design.
    
    Args:
        host (str): The hostname or IP address of the PostgreSQL server.
        port (int): The port number of the PostgreSQL server.
        user (str): The username for connecting to the PostgreSQL database.
        password (str): The password for connecting to the PostgreSQL database.
        db_name (str): The name of the PostgreSQL database.
        schema_name (str): The name of the schema within the database.
        engine (str, optional): The diagram generation engine to use (e.g., 'plantuml', 'dot-r', 'dbml-r', 'eralchemy'). 
                                If None, diagrams are generated using multiple engines. Defaults to None.
        direction (str, optional): The direction for PlantUML and DBML rendering ('1' or other values). Defaults to '1'.
        output_path (str, optional): The path where the generated diagram files will be saved. Defaults to None.
    
    Returns:
        None: The method generates diagram files as a side effect.
    """
    try:
        answer = \
            PostgreSQL_handler(host, port, user, password, db_name, schema_name).start_handler()
    except NameError:
        print('No tables found!')
        raise
    else:
        if not answer:
            print('Failed to get database data.')

    tables_structure, foreign_keys_for_diagram_builder, keys_in_table, \
        number_of_keys, primary_keys, column_types = answer

    if engine == 'plantuml':
        PlantUMLBilder(db_name, output_path).start_handler(
            tables_structure, foreign_keys_for_diagram_builder, keys_in_table, primary_keys, direction
        )

    elif engine == 'dot-r':
        Graphviz_handler(db_name, output_path).start_handler(
            tables_structure, foreign_keys_for_diagram_builder, primary_keys
        )

    elif engine == 'dbml-r':
        DBMLRenderer(db_name, output_path).start_handler(
            tables_structure, foreign_keys_for_diagram_builder, primary_keys, column_types, direction
        )

    elif engine == 'eralchemy':
        ERAlchemyHandler(db_name, user, password, host, output_path).start_handler()

    else:
        DBMLRenderer(db_name, output_path).start_handler(
             tables_structure, foreign_keys_for_diagram_builder, primary_keys, column_types, direction
        )
        PlantUMLBilder(db_name, output_path).start_handler(
            tables_structure, foreign_keys_for_diagram_builder, keys_in_table, primary_keys, direction
        )
        ERAlchemyHandler(
            db_name, user, password, host, output_path
        ).start_handler()
        Graphviz_handler(db_name, output_path).start_handler(
            tables_structure, foreign_keys_for_diagram_builder, primary_keys
        )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Diagram Builder")
    parser.add_argument("--host", required=True, help="Database host")
    parser.add_argument("--port", required=True, help="Database port")
    parser.add_argument("--user", required=True, help="Database user")
    parser.add_argument("--password", required=True, help="Database password")
    parser.add_argument("--db_name", required=True, help="Database name")
    parser.add_argument("--schema_name", required=True, help="Schema name")
    parser.add_argument(
        "--engine",
        help="Select how the diagram is rendered. Available 4 type.\n"
             "PlantUML - write 'plantuml'.\nDBML-renderer - write 'dbml-r'.\n"
             "Eralchemy - write 'eralchemy'.\n"
             "DOT-renderer - write 'dot-r'."
    )
    parser.add_argument(
        "--direction", required=False, help="By default is '1', can be also '2'. Affects the layout of tables."
    )
    parser.add_argument("--output_path", required=False, help="Output path. Diagrams will be saved in this path.")

    args = parser.parse_args()
    main(
        args.host, args.port, args.user, args.password, args.db_name,
        args.schema_name, args.engine, args.direction, args.output_path
    )
