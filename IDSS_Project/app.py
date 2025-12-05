import os
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import uuid

# Import the core logic and utilities
from processing.file_handler import convert_to_analyzable_image, generate_temp_output_path, cleanup_files, setup_upload_directory, UPLOAD_DIR
from core_analysis.mode1_forensics import run_ela_analysis
from core_analysis.mode2_comparison import run_comparative_analysis

# --- 1. APPLICATION SETUP ---
app = Flask(__name__)
# Ensure the upload directory is set up when the app starts
setup_upload_directory()

# ... after app = Flask(__name__)

# Route to serve the main frontend page
@app.route('/')
def index():
    # NOTE: You would typically use render_template, but we use send_from_directory
    # for simplicity since we don't need a templating engine (Jinja).
    return send_from_directory('static', 'index.html')

# Route to serve the generated images from the uploads folder
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)

@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serves files from the static directory."""
    return send_from_directory('static', filename)
# ... rest of your routes (like @app.route('/analyze_document', methods=['POST']))

# Allowed file extensions for upload (must be convertible by our file_handler)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- 2. MAIN ANALYSIS ROUTE ---

@app.route('/', methods=['GET'])
def home():
    """Simple check to confirm the server is running."""
    return jsonify({
        "status": "Server is running", 
        "message": "Send a POST request to /analyze_document to start analysis."
    }), 200

@app.route('/analyze_document', methods=['GET', 'POST'])
def analyze_document():
    """
    Handles file uploads and triggers the appropriate analysis mode.
    
    Expected Form Data:
    - mode: 'single' or 'comparative'
    - document: (File) The main document to analyze (required for both modes)
    - gold_document: (File, optional) The reference document (required for 'comparative' mode)
    """
    
    # 2.1. Basic Request Validation
    if 'mode' not in request.form:
        return jsonify({"error": "Missing 'mode' parameter ('single' or 'comparative')."}), 400

    mode = request.form['mode'].lower()
    
    if mode not in ['single', 'comparative']:
        return jsonify({"error": "Invalid mode specified. Must be 'single' or 'comparative'."}), 400

    if 'document' not in request.files:
        return jsonify({"error": "Missing 'document' file upload."}), 400

    # 2.2. File Handling and Standardization
    doc_file = request.files['document']
    
    if not doc_file.filename or not allowed_file(doc_file.filename):
        return jsonify({"error": "Invalid or disallowed file type for document."}), 400

    unique_id = str(uuid.uuid4())
    uploaded_path = os.path.join(UPLOAD_DIR, secure_filename(f"{unique_id}_doc_{doc_file.filename}"))
    doc_file.save(uploaded_path)
    
    # Standardize the uploaded document (PDF to JPEG, etc.)
    analyzed_doc_path = ""
    file_paths_to_cleanup = [uploaded_path]
    try:
        analyzed_doc_path = convert_to_analyzable_image(uploaded_path)
        file_paths_to_cleanup.append(analyzed_doc_path)
    except Exception as e:
        cleanup_files(*file_paths_to_cleanup)
        return jsonify({"error": f"Document conversion failed: {str(e)}"}), 500

    final_result = {}

    # --- 3. MODE 1: SINGLE DOCUMENT ANALYSIS (ELA) ---
    if mode == 'single':
        
        ela_output_path = generate_temp_output_path(unique_id, "ela_map")
        file_paths_to_cleanup.append(ela_output_path)
        
        final_result = run_ela_analysis(analyzed_doc_path, ela_output_path)

    # --- 4. MODE 2: COMPARATIVE ANALYSIS (OCR & Alignment) ---
    elif mode == 'comparative':
        
        if 'gold_document' not in request.files:
            cleanup_files(*file_paths_to_cleanup)
            return jsonify({"error": "Missing 'gold_document' file for comparative mode."}), 400
            
        gold_file = request.files['gold_document']
        if not gold_file.filename or not allowed_file(gold_file.filename):
            cleanup_files(*file_paths_to_cleanup)
            return jsonify({"error": "Invalid or disallowed file type for gold document."}), 400

        # Save and standardize Gold Document
        gold_uploaded_path = os.path.join(UPLOAD_DIR, secure_filename(f"{unique_id}_gold_{gold_file.filename}"))
        gold_file.save(gold_uploaded_path)
        file_paths_to_cleanup.append(gold_uploaded_path)
        
        gold_analyzed_path = ""
        try:
            gold_analyzed_path = convert_to_analyzable_image(gold_uploaded_path)
            file_paths_to_cleanup.append(gold_analyzed_path)
        except Exception as e:
            cleanup_files(*file_paths_to_cleanup)
            return jsonify({"error": f"Gold document conversion failed: {str(e)}"}), 500
        
        # Prepare output path for the document with red bounding boxes
        comparison_output_path = generate_temp_output_path(unique_id, "comparison_map")
        file_paths_to_cleanup.append(comparison_output_path)

        final_result = run_comparative_analysis(gold_analyzed_path, analyzed_doc_path, comparison_output_path)
        
    # 5. Final Response Formatting and Cleanup
    
    # Convert local paths to URLs for the user, assuming the application serves files 
    # from a '/static/uploads' route (or similar, needs proper web server configuration).
    # For this example, we'll just return the relative path.
    if 'visual_output_path' in final_result and final_result['visual_output_path']:
        final_result['visual_output_url'] = final_result['visual_output_path']
        del final_result['visual_output_path']
    
    # Crucial Step: Clean up all temporary files on the server
    cleanup_files(*file_paths_to_cleanup)

    return jsonify(final_result), 200

# --- 6. RUN THE APP ---
if __name__ == '__main__':
    # Running in debug mode for development; use a proper WSGI server in production
    app.run(debug=True, port=5000)