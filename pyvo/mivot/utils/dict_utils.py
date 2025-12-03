"""
Utility class to process dictionary.
"""
import json
import logging
from pyvo.mivot.utils.exceptions import MivotException
from pyvo.mivot.utils.json_encoder import MivotJsonEncoder


class DictUtils:
    """
    Static class implementing convenient operations on dictionaries.
    """

    @staticmethod
    def read_dict_from_file(filename, fatal=False):
        """
        Read a dictionary from a file and raise an exception if something goes wrong.
        Parameters:
        - filename (str): The filename. Any file that can be processed by json.load is accepted
        - fatal (bool): Triggers a system exit if True.
        Returns:
        - dict: The dictionary extracted from the file.
        Raises:
        - DataFormatException: If the file has an incorrect format.
        """
        try:
            with open(filename, 'r') as file:
                try:
                    return json.load(file)
                except json.JSONDecodeError as e:
                    error_msg = f"Invalid JSON format in file {filename}: {str(e)}"
                    logging.error(error_msg)
                    if fatal:
                        raise SystemExit(error_msg)
                    raise MivotException(error_msg)
        except IOError as e:
            error_msg = f"Error reading file {filename}: {str(e)}"
            logging.error(error_msg)
            if fatal:
                raise SystemExit(error_msg)
            raise MivotException(error_msg)

    @staticmethod
    def _get_pretty_json(dictionary):
        """
        Return a pretty string representation of the dictionary.
        Parameters:
        - dictionary (dict): The dictionary.
        Returns:
        - str: A pretty string representation of the dictionary.
        """
        return json.dumps(dictionary, indent=4, cls=MivotJsonEncoder)

    @staticmethod
    def print_pretty_json(dictionary):
        """
        Print out a pretty string representation of the dictionary.
        Parameters:
        - dictionary (dict): The dictionary.
        """
        print(DictUtils._get_pretty_json(dictionary))
