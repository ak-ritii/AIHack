import pytesseract
from PIL import Image

def get_structured_ocr_data(image_path: str) -> list:
    """
    Performs OCR on an image and returns a list of dictionaries containing 
    text and bounding box data for fields.

    Args:
        image_path: Path to the standardized document image.

    Returns:
        A list of dictionaries: [{'text': '...', 'box': [x1, y1, x2, y2], 'confidence': ...}, ...]
    """
    try:
        # Tesseract's 'data.frame' output provides detailed bounding box info
        data = pytesseract.image_to_data(Image.open(image_path), output_type=pytesseract.Output.DATAFRAME)
        
        # Filter for actual text words/lines (conf > 0 and not empty text)
        valid_data = data[data.conf > 0].dropna(subset=['text'])
        
        structured_output = []
        for index, row in valid_data.iterrows():
            # Calculate coordinates [x1, y1, x2, y2]
            x1 = row['left']
            y1 = row['top']
            x2 = row['left'] + row['width']
            y2 = row['top'] + row['height']
            
            # Simple heuristic: Combine words from the same line into "fields" 
            # (More complex aggregation is needed for production, but this handles basic comparison)
            
            # For simplicity in this implementation, we return individual words/lines
            structured_output.append({
                'text': row['text'],
                'box': [x1, y1, x2, y2],
                'page_num': row['page_num'],
                'block_num': row['block_num'],
                'line_num': row['line_num'],
                'confidence': row['conf']
            })
            
        return structured_output
    except Exception as e:
        print(f"OCR failed for {image_path}: {e}")
        return []