import numpy as np
from PIL import Image, ImageChops
# New Import for robust text comparison
from Levenshtein import ratio 

# --- CONSTANTS ---
ELA_QUALITY = 85  # Low quality used for compression step (Affects ELA sensitivity)
ELA_MAX_STD = 30  # Max expected standard deviation for a clean document (Used for S1 scoring)
SCORE_THRESHOLD = 70 # Classification threshold

def run_ela_analysis(image_path: str, temp_ela_output_path: str) -> dict:
    """
    Performs Error Level Analysis (ELA) on a single document image.

    Args:
        image_path: Path to the high-quality source image (e.g., in /uploads).
        temp_ela_output_path: Path to save the resulting ELA difference map image.

    Returns:
        A dictionary containing the authenticity score, classification, and rationale.
    """
    try:
        # 1. Load the original image
        img_original = Image.open(image_path).convert('RGB')
        
        # 2. Resave the image at low quality (Compression Step)
        img_original.save(temp_ela_output_path, 'JPEG', quality=ELA_QUALITY)
        
        # 3. Load the compressed image
        img_compressed = Image.open(temp_ela_output_path).convert('RGB')
        
        # 4. Calculate the Absolute Difference Map (ELA Map)
        ela_diff = ImageChops.difference(img_original, img_compressed)
        
        # Convert the difference map to a NumPy array for scoring
        ela_array = np.array(ela_diff, dtype=np.uint8)
        
        # Reshape to a 1D array of pixel intensity values (ignoring color channels for simple intensity analysis)
        intensity_values = np.mean(ela_array, axis=2).flatten()
        
        # --- SCORING (Step 2.3) ---
        
        # Calculate Standard Deviation (Key metric for localized tampering)
        std_dev_ela = np.std(intensity_values)
        
        # Calculate Authenticity Score (S1)
        capped_std = min(std_dev_ela, ELA_MAX_STD)
        s1_score = int(100 * (1 - (capped_std / ELA_MAX_STD)))
        
        # --- CLASSIFICATION & RATIONALE ---
        
        classification = "Tampered" if s1_score < SCORE_THRESHOLD else "Not Tampered"
        
        if classification == "Tampered":
            rationale = (f"High localized pixel variance detected (Standard Deviation: {std_dev_ela:.2f}) "
                         f"via Error Level Analysis (ELA) in potential edit regions.")
        else:
            rationale = (f"Low pixel variance detected (Standard Deviation: {std_dev_ela:.2f}). The document "
                         f"shows uniform compression history consistent with an original file.")
                         
        # --- VISUAL OUTPUT (Step 2.4) ---
        # Scale the difference image for better visualization
        scale_factor = 15
        visual_array = (ela_array * scale_factor).clip(0, 255).astype(np.uint8)
        
        Image.fromarray(visual_array).save(temp_ela_output_path)


        return {
            "authenticity_score": s1_score,
            "classification": classification,
            "rationale": rationale,
            "visual_output_path": temp_ela_output_path
        }

    except Exception as e:
        return {
            "authenticity_score": 0,
            "classification": "Error",
            "rationale": f"Processing error during ELA: {e}",
            "visual_output_path": ""
        }