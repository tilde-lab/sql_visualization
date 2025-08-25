"""
Saving an image to a specific address.
"""
import shutil


class Saver():
    """
    That class saves images in a specific path, which given as an optional argument.
    """

    def __init__(self, output_path, img_name):
        """
        Initializes the ImageWriter object to prepare for saving a database schema diagram.
        
        Args:
            output_path (str): The directory where the image will be saved.
            img_name (str): The filename for the image, including extension (e.g., "image.png").
        
        Fields initialized:
            self.output_path (str):  The directory where the image will be saved.
            self.img_name (str): The filename for the image, including extension (e.g., "image.png").
        
        Returns:
            None
        
        Why:
        This method sets up the necessary information to save a generated diagram representing a database schema. By storing the output path and desired filename, it ensures that the diagram can be correctly saved to the user's specified location with the chosen name when the `save` method is called.
        """
        self.output_path = output_path
        self.img_name = img_name

    def save(self):
        """
        Moves the generated diagram image from a temporary location to the specified output path.
        
                Args:
                    self: The instance of the Saver class containing the image name and output path.
        
                Returns:
                    None
        
                Raises:
                    FileNotFoundError: If the source file does not exist or the destination already exists.
        """
        try:
            shutil.move(f'./diagram_folder/{self.img_name}', self.output_path)
        except:
            print(f'Incorrect path to output or "{self.img_name}" already exist.')