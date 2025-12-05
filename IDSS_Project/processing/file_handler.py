import os
import uuid
import shutil
from PIL import Image
from subprocess import run, PIPE

UPLOAD_DIR = 'uploads'
FINAL_IMAGE_FORMAT = 'JPEG'
FINAL_IMAGE_QUALITY = 95 # High quality for analysis input

def setup_upload_directory():
    """Ensures the upload directory exists."""
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

def convert_to_analyzable_image(source_path: str) -> str:
    """
    Converts any supported file (JPEG, PNG, PDF) to a standardized high-quality JPEG.

    Args:
        source_path: Path to the original file uploaded by the user.

    Returns:
        The path to the new, standardized JPEG image file.
    """
    base_name = str(uuid.uuid4()) # Generate unique ID for the new file
    output_path = os.path.join(UPLOAD_DIR, f"{base_name}.{FINAL_IMAGE_FORMAT.lower()}")
    file_extension = os.path.splitext(source_path)[1].lower()

    if file_extension == '.pdf':
        print(f"Converting PDF: {source_path}")
        
        # The path pdftoppm saves to when using -singlefile
        generated_png_path = os.path.join(UPLOAD_DIR, f"{base_name}.png")
        
        # Use Poppler's pdftoppm to convert PDF to PNG image
        # Added -r 300 (DPI) for better quality OCR/ELA and corrected output path for -singlefile
        command = [
            'pdftoppm', 
            '-png', 
            '-singlefile', 
            '-r', '300', # Increased resolution for better analysis
            source_path, 
            generated_png_path[:-4] # pdftoppm requires the path prefix without extension
        ]
        
        try:
            result = run(command, check=True, stdout=PIPE, stderr=PIPE)
            
            # Now load the generated PNG file
            img = Image.open(generated_png_path).convert('RGB')
            img.save(output_path, FINAL_IMAGE_FORMAT, quality=FINAL_IMAGE_QUALITY)
            
            # Clean up the intermediate PNG file
            os.remove(generated_png_path)
            
        except FileNotFoundError:
            raise EnvironmentError("Poppler (pdftoppm) not found. Please install poppler-utils.")
        except Exception as e:
            raise Exception(f"PDF conversion failed: {e}. Output: {result.stderr.decode()}")
            
    else:
        # Assume it's an image file (JPEG, PNG, etc.) - use PIL to standardize
        try:
            img = Image.open(source_path).convert('RGB')
            img.save(output_path, FINAL_IMAGE_FORMAT, quality=FINAL_IMAGE_QUALITY)
        except Exception as e:
            raise Exception(f"Image standardization failed: {e}")

    return output_path

def generate_temp_output_path(identifier: str, suffix: str) -> str:
    """Generates a unique, temporary path for analysis output (e.g., ELA map, difference map)."""
    file_name = f"{uuid.uuid4()}_{identifier}_{suffix}.png"
    return os.path.join(UPLOAD_DIR, file_name)

def cleanup_files(*file_paths: str):
    """Deletes the specified files from the system after analysis."""
    for path in file_paths:
        if os.path.exists(path):
            os.remove(path)
            # print(f"Cleaned up: {path}")

def cleanup_all():
    """Deletes the entire upload directory."""
    if os.path.exists(UPLOAD_DIR):
        shutil.rmtree(UPLOAD_DIR)
        print(f"Cleaned up directory: {UPLOAD_DIR}")
        setup_upload_directory() # Recreate the empty directory

# Initialize the directory when the module is imported
setup_upload_directory()