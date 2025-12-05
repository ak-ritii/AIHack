document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('analysis-form');
    const modeInputs = document.querySelectorAll('input[name="mode"]');
    const goldUploadGroup = document.getElementById('gold-upload-group');
    const goldDocumentInput = document.getElementById('gold_document');
    const loadingSpinner = document.getElementById('loading-spinner');
    const resultsContainer = document.getElementById('results-container');
    const errorMessage = document.getElementById('error-message');

    // Function to toggle Gold Document upload based on mode
    function toggleGoldUpload() {
        const selectedMode = document.querySelector('input[name="mode"]:checked').value;
        if (selectedMode === 'comparative') {
            goldUploadGroup.style.display = 'block';
            goldDocumentInput.setAttribute('required', 'required');
        } else {
            goldUploadGroup.style.display = 'none';
            goldDocumentInput.removeAttribute('required');
        }
    }

    modeInputs.forEach(input => input.addEventListener('change', toggleGoldUpload));
    toggleGoldUpload(); // Initial check

    // Main form submission handler
    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Reset previous results/errors
        resultsContainer.style.display = 'none';
        errorMessage.style.display = 'none';
        errorMessage.textContent = '';
        loadingSpinner.style.display = 'inline-block';

        const formData = new FormData(form);
        const url = '/analyze_document'; // Matches the Flask route

        try {
            const response = await fetch(url, {
                method: 'POST',
                body: formData 
            });

            if (!response.ok) {
                // Handle non-200 responses (e.g., 400, 500 errors from Flask)
                const errorData = await response.json();
                throw new Error(errorData.error || `Server error: ${response.status}`);
            }

            const data = await response.json();
            displayResults(data);

        } catch (error) {
            errorMessage.textContent = `Analysis Failed: ${error.message}`;
            errorMessage.style.display = 'block';
        } finally {
            loadingSpinner.style.display = 'none';
        }
    });

    // Function to render the results
    function displayResults(data) {
        document.getElementById('result-classification').textContent = data.classification;
        document.getElementById('result-score').textContent = data.authenticity_score;
        document.getElementById('result-rationale').textContent = data.rationale;
        
        const visualImg = document.getElementById('result-visual');

        if (data.visual_output_url) {
            // NOTE: Since the image is saved in the server's /uploads directory, 
            // the server needs to be configured to serve this directory statically.
            // For now, we assume Flask serves the image from the path returned.
            // In a production setup, you would typically serve these images via Nginx/Apache or S3.
            visualImg.src = data.visual_output_url; 
            visualImg.style.display = 'block';
            document.querySelector('.visual-heading').style.display = 'block';
        } else {
            visualImg.style.display = 'none';
            document.querySelector('.visual-heading').style.display = 'none';
        }
        
        // Style classification based on result
        const classificationSpan = document.getElementById('result-classification');
        if (data.classification === 'Tampered') {
            classificationSpan.style.color = 'red';
        } else {
            classificationSpan.style.color = 'green';
        }
        
        resultsContainer.style.display = 'block';
    }
});