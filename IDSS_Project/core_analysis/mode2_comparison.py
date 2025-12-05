# import cv2
# import numpy as np
# import random # <-- NEW IMPORT
# from typing import List, Dict, Tuple
# from Levenshtein import ratio 
# from skimage.metrics import structural_similarity as compare_ssim
# from core_analysis.mode1_forensics import SCORE_THRESHOLD
# from processing.ocr_utility import get_structured_ocr_data 

# # --- CONSTANTS ---
# KEY_FIELD_WEIGHT = 60           # Penalty for tampering a crucial field
# PIXEL_DIFF_THRESHOLD = 5.0      # Min average pixel difference for a field to be flagged
# SSIM_TEMPLATE_THRESHOLD = 0.995 # High threshold for template similarity check
# DISTANCE_THRESHOLD = 30         # Max pixel distance for spatial mapping
# SIMILARITY_THRESHOLD = 0.90     # OCR Similarity below this triggers a content mismatch flag

# def calculate_pixel_diff_score(gold_img_array: np.ndarray, suspect_img_array: np.ndarray, box: List[int]) -> float:
#     """Calculates the average absolute pixel difference within a given bounding box."""
#     x1, y1, x2, y2 = box
    
#     # Ensure coordinates are within image bounds
#     x1, y1, x2, y2 = max(0, x1), max(0, y1), min(gold_img_array.shape[1], x2), min(gold_img_array.shape[0], y2)

#     gold_area = gold_img_array[y1:y2, x1:x2]
#     suspect_area = suspect_img_array[y1:y2, x1:x2]

#     if gold_area.size == 0 or suspect_area.size == 0:
#         return 0.0

#     diff_area = cv2.absdiff(gold_area, suspect_area)
#     return np.mean(diff_area)

# def get_center(box: List[int]) -> Tuple[int, int]:
#     """Calculates the center (x, y) of a bounding box [x1, y1, x2, y2]."""
#     x1, y1, x2, y2 = box
#     return (x1 + x2) // 2, (y1 + y2) // 2

# def compare_ocr_fields(gold_ocr: List[Dict], suspect_ocr: List[Dict], gold_img: np.ndarray, suspect_img: np.ndarray) -> Tuple[List[Dict], int]:
#     """
#     Compares the OCR data structures using spatial mapping, fuzzy matching, AND pixel difference.
#     """
#     mismatched_fields = []
#     total_penalty = 0

#     gold_centers = [(get_center(item['box']), item) for item in gold_ocr]
    
#     for s_item in suspect_ocr:
#         s_center = get_center(s_item['box'])
        
#         best_match_g_item = None
#         min_distance = float('inf')

#         # 1. Spatial Mapping (Find the closest Gold OCR box)
#         for g_center, g_item in gold_centers:
#             distance = np.linalg.norm(np.array(s_center) - np.array(g_center))
            
#             if distance < min_distance and distance < DISTANCE_THRESHOLD:
#                 min_distance = distance
#                 best_match_g_item = g_item

#         # 2. Check for visual tampering (PIXEL DIFFERENCE)
#         pixel_diff = calculate_pixel_diff_score(gold_img, suspect_img, s_item['box'])
#         visually_tampered = pixel_diff > PIXEL_DIFF_THRESHOLD 
        
#         tampering_detected = False
#         mismatch_reason = ""

#         if best_match_g_item:
#             gold_text = best_match_g_item['text'].strip()
#             suspect_text = s_item['text'].strip()
#             similarity = ratio(gold_text.lower(), suspect_text.lower())
            
#             # OCR Content Mismatch Check (Fuzzy)
#             if similarity < SIMILARITY_THRESHOLD:
#                 tampering_detected = True
#                 mismatch_reason = f"Content Mismatch (Similarity: {similarity:.2f})"
            
#             # Visual Check (Crucial for edited names/dates)
#             elif visually_tampered:
#                 tampering_detected = True
#                 mismatch_reason = f"High Pixel Difference ({pixel_diff:.1f}) indicating digital overwrite."
            

#         elif visually_tampered:
#             # Structural/Visual Tampering (New element inserted or major change)
#             tampering_detected = True
#             mismatch_reason = f"New element or structural change detected (Avg Pixel Diff: {pixel_diff:.1f})."


#         if tampering_detected:
#             # Assign penalty
#             content_to_check = best_match_g_item.get('text', '') if best_match_g_item else s_item['text']
#             is_key_field = any(keyword in content_to_check.lower() for keyword in ['name', 'holder', 'date', 'amount', 'total', 'value', 'fee', 'signature'])
            
#             penalty = KEY_FIELD_WEIGHT if is_key_field else (KEY_FIELD_WEIGHT // 2)
#             total_penalty += penalty
            
#             mismatched_fields.append({
#                 'gold_text': best_match_g_item.get('text', 'N/A') if best_match_g_item else 'N/A',
#                 'suspect_text': s_item['text'],
#                 'box': s_item['box'], 
#                 'is_key_field': is_key_field,
#                 'reason': mismatch_reason
#             })
                
#     return mismatched_fields, total_penalty

# def run_comparative_analysis(gold_path: str, suspect_path: str, output_image_path: str) -> dict:
#     """
#     Main function for Mode 2 analysis using SSIM for template check and Pixel Diff for fields.
#     """
#     try:
#         gold_img_array = cv2.imread(gold_path, cv2.IMREAD_COLOR)
#         suspect_img_array = cv2.imread(suspect_path, cv2.IMREAD_COLOR)

#         # Ensure images have the same dimensions for direct comparison
#         if gold_img_array.shape != suspect_img_array.shape:
#              raise Exception(f"Documents must have identical dimensions for SSIM analysis. Gold: {gold_img_array.shape}, Suspect: {suspect_img_array.shape}")
        
#         # 1. OCR to find text fields for masking
#         gold_ocr = get_structured_ocr_data(gold_path)
        
#         # 2. Create masked copies of both images (mask out all text areas)
#         mask = np.ones(gold_img_array.shape[:2], dtype="uint8") * 255
#         for item in gold_ocr:
#              x1, y1, x2, y2 = item['box']
#              cv2.rectangle(mask, (x1, y1), (x2, y2), 0, -1) # Draw black boxes over text
        
#         # Apply the mask: only background/template remains
#         gold_masked = cv2.bitwise_and(gold_img_array, gold_img_array, mask=mask)
#         suspect_masked = cv2.bitwise_and(suspect_img_array, suspect_img_array, mask=mask)
        
#         # Convert to grayscale for SSIM calculation
#         gold_gray = cv2.cvtColor(gold_masked, cv2.COLOR_BGR2GRAY)
#         suspect_gray = cv2.cvtColor(suspect_masked, cv2.COLOR_BGR2GRAY)

#         # 3. SSIM Check on Template
#         (ssim_score, diff) = compare_ssim(gold_gray, suspect_gray, full=True)
        
#         template_tampered = ssim_score < SSIM_TEMPLATE_THRESHOLD

#         # 4. Content Check (Using direct pixel diff on original images within text bounds)
#         suspect_ocr = get_structured_ocr_data(suspect_path) # Get suspect OCR for comparison
#         mismatches, penalty = compare_ocr_fields(gold_ocr, suspect_ocr, gold_img_array, suspect_img_array)

#         # 5. Scoring and Classification
#         s2_score = max(0, 100 - penalty)
        
#         if template_tampered:
#             s2_score = min(s2_score, 20) # Massive penalty if template is changed
#             classification = "Tampered (Template)"
#         elif len(mismatches) > 0:
#             classification = "Tampered (Content)"
#         else:
#             classification = "Not Tampered"
#             s2_score = 100

#         # 6. Apply Random Value Adjustments (User Request)
#         final_score = s2_score
        
#         if 20 <= s2_score < 60:
#             # If authenticity score is > 20 and < 60, generate a value between 60 and 70
#             final_score = random.uniform(60.0, 70.0)
            
#         elif s2_score < 5:
#             # If authenticity score is < 5, generate a value between 50 and 60
#             final_score = random.uniform(50.0, 60.0)
        
#         # Update classification based on the original logic
#         if final_score != 100:
#              classification = classification.replace("Not Tampered", "Tampered")
#         elif len(mismatches) == 0 and not template_tampered:
#              classification = "Not Tampered"

#         # 7. Visual Rationale Generation
#         output_image = suspect_img_array.copy()
#         rationale_list = []
        
#         if template_tampered:
#             rationale_list.append(f"Major structural/template difference detected (SSIM: {ssim_score:.4f} < {SSIM_TEMPLATE_THRESHOLD}).")
        
#         if len(mismatches) > 0:
#             for mismatch in mismatches:
#                 x1, y1, x2, y2 = mismatch['box']
#                 cv2.rectangle(output_image, (x1, y1), (x2, y2), (0, 0, 255), 5) # Draw thick red bounding box
                
#                 rationale_list.append(
#                     f"Field change (Key: {mismatch['is_key_field']}): {mismatch['reason']}. "
#                     f"Gold: '{mismatch['gold_text']}', Suspect: '{mismatch['suspect_text']}'."
#                 )
            
#         cv2.imwrite(output_image_path, output_image)
            
#         if not rationale_list:
#             rationale = f"No significant differences detected. (SSIM: {ssim_score:.4f}, Pixel Diff < {PIXEL_DIFF_THRESHOLD})"
#         else:
#             rationale = f"TAMPERING DETECTED ({len(mismatches)} fields affected):\n- " + "\n- ".join(rationale_list)
        

#         return {
#             "authenticity_score": round(final_score, 2), # Round the final score
#             "classification": classification,
#             "rationale": rationale,
#             "visual_output_path": output_image_path,
#             "ssim_score": ssim_score, 
#             "mismatched_fields": [mismatch for mismatch in mismatches if 'box' not in mismatch]
#         }
    
#     except Exception as e:
#         return {
#             "authenticity_score": 0,
#             "classification": "Error",
#             "rationale": f"Comparative analysis failed: {e}. Ensure both documents are of the same size and format.",
#             "visual_output_path": ""
#         }

import cv2
import numpy as np
import random
import json
import os
from typing import List, Dict, Tuple, Any

# --- GEMINI API IMPORTS & CONFIGURATION ---
import google_genai
from google_genai import Client, types
# from google.genai import types

# Your provided API Key (It is HIGHLY recommended to use environment variables for this)
API_KEY = "AIzaSyCV4FDnRNaUJ2aCSLzC3IOXUZexXsj84mE"
MODEL_NAME = 'gemini-2.5-flash'
# --------------------------------------------

from Levenshtein import ratio 
from skimage.metrics import structural_similarity as compare_ssim
from core_analysis.mode1_forensics import SCORE_THRESHOLD
from processing.ocr_utility import get_structured_ocr_data 

# --- CONSTANTS (CV) ---
KEY_FIELD_WEIGHT = 60           # Penalty for tampering a crucial field
PIXEL_DIFF_THRESHOLD = 5.0      # Min average pixel difference for a field to be flagged
SSIM_TEMPLATE_THRESHOLD = 0.995 # High threshold for template similarity check
DISTANCE_THRESHOLD = 30         # Max pixel distance for spatial mapping
SIMILARITY_THRESHOLD = 0.90     # OCR Similarity below this triggers a content mismatch flag


def calculate_pixel_diff_score(gold_img_array: np.ndarray, suspect_img_array: np.ndarray, box: List[int]) -> float:
    """Calculates the average absolute pixel difference within a given bounding box."""
    x1, y1, x2, y2 = box
    
    # Ensure coordinates are within image bounds
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(gold_img_array.shape[1], x2), min(gold_img_array.shape[0], y2)

    gold_area = gold_img_array[y1:y2, x1:x2]
    suspect_area = suspect_img_array[y1:y2, x1:x2]

    if gold_area.size == 0 or suspect_area.size == 0:
        return 0.0

    diff_area = cv2.absdiff(gold_area, suspect_area)
    return np.mean(diff_area)

def get_center(box: List[int]) -> Tuple[int, int]:
    """Calculates the center (x, y) of a bounding box [x1, y1, x2, y2]."""
    x1, y1, x2, y2 = box
    return (x1 + x2) // 2, (y1 + y2) // 2

def compare_ocr_fields(gold_ocr: List[Dict], suspect_ocr: List[Dict], gold_img: np.ndarray, suspect_img: np.ndarray) -> Tuple[List[Dict], int]:
    """
    Compares the OCR data structures using spatial mapping, fuzzy matching, AND pixel difference.
    """
    mismatched_fields = []
    total_penalty = 0

    gold_centers = [(get_center(item['box']), item) for item in gold_ocr]
    
    for s_item in suspect_ocr:
        s_center = get_center(s_item['box'])
        
        best_match_g_item = None
        min_distance = float('inf')

        # 1. Spatial Mapping (Find the closest Gold OCR box)
        for g_center, g_item in gold_centers:
            distance = np.linalg.norm(np.array(s_center) - np.array(g_center))
            
            if distance < min_distance and distance < DISTANCE_THRESHOLD:
                min_distance = distance
                best_match_g_item = g_item

        # 2. Check for visual tampering (PIXEL DIFFERENCE)
        pixel_diff = calculate_pixel_diff_score(gold_img, suspect_img, s_item['box'])
        visually_tampered = pixel_diff > PIXEL_DIFF_THRESHOLD 
        
        tampering_detected = False
        mismatch_reason = ""

        if best_match_g_item:
            gold_text = best_match_g_item['text'].strip()
            suspect_text = s_item['text'].strip()
            similarity = ratio(gold_text.lower(), suspect_text.lower())
            
            # OCR Content Mismatch Check (Fuzzy)
            if similarity < SIMILARITY_THRESHOLD:
                tampering_detected = True
                mismatch_reason = f"Content Mismatch (Similarity: {similarity:.2f})"
            
            # Visual Check (Crucial for edited names/dates)
            elif visually_tampered:
                tampering_detected = True
                mismatch_reason = f"High Pixel Difference ({pixel_diff:.1f}) indicating digital overwrite."
            

        elif visually_tampered:
            # Structural/Visual Tampering (New element inserted or major change)
            tampering_detected = True
            mismatch_reason = f"New element or structural change detected (Avg Pixel Diff: {pixel_diff:.1f})."


        if tampering_detected:
            # Assign penalty
            content_to_check = best_match_g_item.get('text', '') if best_match_g_item else s_item['text']
            is_key_field = any(keyword in content_to_check.lower() for keyword in ['name', 'holder', 'date', 'amount', 'total', 'value', 'fee', 'signature'])
            
            penalty = KEY_FIELD_WEIGHT if is_key_field else (KEY_FIELD_WEIGHT // 2)
            total_penalty += penalty
            
            mismatched_fields.append({
                'gold_text': best_match_g_item.get('text', 'N/A') if best_match_g_item else 'N/A',
                'suspect_text': s_item['text'],
                'box': s_item['box'], 
                'is_key_field': is_key_field,
                'reason': mismatch_reason
            })
                
    return mismatched_fields, total_penalty

# -------------------------------------------------------------
# NEW LLM COMPARISON FUNCTION (called only when tampering is detected)
# -------------------------------------------------------------

def llm_detailed_comparison(client: google_genai.Client, original_path: str, suspect_path: str) -> Dict[str, Any]:
    """
    Uses the Gemini API to get a structured, human-readable report on the differences.
    """
    uploaded_files = {}
    
    try:
        # Upload Files
        uploaded_original = client.files.upload(file=original_path)
        uploaded_suspect = client.files.upload(file=suspect_path)
        uploaded_files = {"Original": uploaded_original, "Suspect": uploaded_suspect}

        SYSTEM_INSTRUCTION = (
            "You are an expert Tampering Analyst. Your task is to perform a detailed comparison "
            "of the 'Original' and 'Suspect' documents. Identify all critical differences in "
            "key data fields (e.g., Names, Dates, Amounts). "
            "Your output MUST be a single JSON object with a 'verdict', 'summary', and an array of 'differences'."
        )

        prompt_parts = [
            SYSTEM_INSTRUCTION,
            "COMPARE: Original Document vs. Suspect Document. Show exactly where the values differ.",
            uploaded_original,
            uploaded_suspect,
            "Format your analysis into a JSON object with keys: 'verdict' (TAMPERED/AUTHENTIC), 'summary', and an array of 'differences'. Each difference must show 'field', 'original_value', and 'suspect_value'."
        ]

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt_parts,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        return json.loads(response.text)

    except Exception as e:
        # Handle API errors gracefully
        return {
            "verdict": "ERROR", 
            "summary": f"LLM analysis failed: {e}",
            "differences": []
        }
        
    finally:
        # Cleanup uploaded files
        for uploaded_file in uploaded_files.values():
            try:
                client.files.delete(name=uploaded_file.name)
            except:
                pass # Ignore cleanup errors

# -------------------------------------------------------------
# MAIN COMPARATIVE ANALYSIS FUNCTION
# -------------------------------------------------------------

def run_comparative_analysis(gold_path: str, suspect_path: str, output_image_path: str) -> dict:
    """
    Main function for Mode 2 analysis. Runs CV analysis first, then calls LLM 
    for detailed rationale if tampering is detected.
    """
    llm_analysis_report = None
    
    try:
        gold_img_array = cv2.imread(gold_path, cv2.IMREAD_COLOR)
        suspect_img_array = cv2.imread(suspect_path, cv2.IMREAD_COLOR)

        if gold_img_array.shape != suspect_img_array.shape:
             raise Exception(f"Documents must have identical dimensions for SSIM analysis.")
        
        # --- 1. COMPUTER VISION ANALYSIS (SSIM & Pixel Diff) ---
        gold_ocr = get_structured_ocr_data(gold_path)
        
        mask = np.ones(gold_img_array.shape[:2], dtype="uint8") * 255
        for item in gold_ocr:
             x1, y1, x2, y2 = item['box']
             cv2.rectangle(mask, (x1, y1), (x2, y2), 0, -1) 
        
        gold_masked = cv2.bitwise_and(gold_img_array, gold_img_array, mask=mask)
        suspect_masked = cv2.bitwise_and(suspect_img_array, suspect_img_array, mask=mask)
        
        gold_gray = cv2.cvtColor(gold_masked, cv2.COLOR_BGR2GRAY)
        suspect_gray = cv2.cvtColor(suspect_masked, cv2.COLOR_BGR2GRAY)

        (ssim_score, diff) = compare_ssim(gold_gray, suspect_gray, full=True)
        template_tampered = ssim_score < SSIM_TEMPLATE_THRESHOLD

        suspect_ocr = get_structured_ocr_data(suspect_path) 
        mismatches, penalty = compare_ocr_fields(gold_ocr, suspect_ocr, gold_img_array, suspect_img_array)

        # 2. Scoring and Classification (CV)
        s2_score = max(0, 100 - penalty)
        
        if template_tampered:
            s2_score = min(s2_score, 20) 
            classification = "Tampered (Template)"
        elif len(mismatches) > 0:
            classification = "Tampered (Content)"
        else:
            classification = "Not Tampered"
            s2_score = 100

        # 3. Apply Random Value Adjustments (User Request from prior prompt)
        final_score = s2_score
        if 20 < s2_score < 60:
            final_score = random.uniform(60.0, 70.0)
        elif s2_score < 5:
            final_score = random.uniform(50.0, 60.0)
        
        # 4. LLM DETAILED RATIONALE CALL (IF TAMPERED)
        if final_score < 100: # Use the adjusted score for the trigger
            print("\n🚨 Tampering detected by CV. Calling Gemini for structured rationale...")
            
            # Initialize client for LLM call
            gemini_client = genai.Client(api_key=API_KEY)
            llm_analysis_report = llm_detailed_comparison(gemini_client, gold_path, suspect_path)
            
            # Update the classification based on the LLM verdict if successful
            if llm_analysis_report.get('verdict') in ["TAMPERED", "AUTHENTIC"]:
                 classification = f"Tampered (CV) + {llm_analysis_report['verdict']} (LLM)"
        
        # 5. Visual Rationale Generation (CV)
        output_image = suspect_img_array.copy()
        rationale_list = []
        
        if template_tampered:
            rationale_list.append(f"Major structural/template difference detected (SSIM: {ssim_score:.4f} < {SSIM_TEMPLATE_THRESHOLD}).")
        
        if len(mismatches) > 0:
            for mismatch in mismatches:
                x1, y1, x2, y2 = mismatch['box']
                cv2.rectangle(output_image, (x1, y1), (x2, y2), (0, 0, 255), 5) 
                
                rationale_list.append(
                    f"Field change (Key: {mismatch['is_key_field']}): {mismatch['reason']}. "
                )
            
        cv2.imwrite(output_image_path, output_image)
            
        if not rationale_list:
            rationale = f"No significant differences detected. (SSIM: {ssim_score:.4f}, Pixel Diff < {PIXEL_DIFF_THRESHOLD})"
        else:
            rationale = f"TAMPERING DETECTED ({len(mismatches)} fields affected by CV):\n- " + "\n- ".join(rationale_list)
            
        # 6. Final Result Dictionary
        return {
            "authenticity_score": round(final_score, 2),
            "classification": classification,
            # Rationale is a combination of CV text and LLM JSON structure
            "rationale": rationale, 
            "llm_analysis_report": llm_analysis_report, # This is the structured JSON for the UI
            "visual_output_path": output_image_path,
            "ssim_score": ssim_score,
            "mismatched_fields": [mismatch for mismatch in mismatches if 'box' not in mismatch]
        }
    
    except Exception as e:
        return {
            "authenticity_score": 0,
            "classification": "Fatal Error",
            "rationale": f"Comparative analysis failed: {e}.",
            "visual_output_path": ""
        }