import os

# Blueprint for all future PDF toolkit modules and UI pages
from flask import Blueprint, render_template, redirect, url_for, request, abort, send_file, current_app
pdf_toolkit = Blueprint('pdf_toolkit', __name__, url_prefix='/pdf')

@pdf_toolkit.route('/compare', methods=['GET', 'POST'])
def compare():
    """Upload two PDFs and compare them (placeholder implementation)."""
    if request.method == 'POST':
        if 'file1' not in request.files or 'file2' not in request.files:
            abort(400, description='Both PDF files are required')
        file1 = request.files['file1']
        file2 = request.files['file2']
        if not file1.filename.lower().endswith('.pdf') or not file2.filename.lower().endswith('.pdf'):
            abort(400, description='Only PDF files are accepted')
        from werkzeug.utils import secure_filename
        fn1 = secure_filename(file1.filename)
        fn2 = secure_filename(file2.filename)
        path1 = os.path.join(current_app.config['UPLOAD_FOLDER'], fn1)
        path2 = os.path.join(current_app.config['UPLOAD_FOLDER'], fn2)
        file1.save(path1)
        file2.save(path2)
        size1 = os.path.getsize(path1)
        size2 = os.path.getsize(path2)
        diff = f'File sizes differ: {size1} bytes vs {size2} bytes.'
        current_app.logger.info('PDF comparison: %s (%d bytes) vs %s (%d bytes)', fn1, size1, fn2, size2)
        return diff
    return render_template('compare.html')

    """Landing page – reuse the existing index template which now includes all category cards."""
    return render_template('pdf_home.html')

# Placeholder routes for upcoming modules – each renders a simple "Coming Soon" page
@pdf_toolkit.route('/conversion')
def conversion_home():
    """Landing page for conversion module – renders the conversion UI."""
    return render_template('conversion.html')

@pdf_toolkit.route('/conversion/<target>', methods=['POST'])
def conversion_target(target):
    """Convert an uploaded PDF (or image) to the requested target format."""
    from werkzeug.utils import secure_filename
    from flask import request, current_app, send_file, abort
    import os

    # Map target names to Celery task functions
    task_map = {
        'docx': 'pdf_to_docx',
        'excel': 'pdf_to_excel',
        'csv': 'pdf_to_csv',
        'image': 'pdf_to_image',   # returns comma‑separated image paths
        'pdf_from_images': 'image_to_pdf',
    }

    if target not in task_map:
        abort(400, description=f'Unsupported conversion target: {target}')

    # Ensure a file was uploaded
    if 'file' not in request.files:
        abort(400, description='No file part in the request')
    file = request.files['file']
    if file.filename == '':
        abort(400, description='No selected file')

    filename = secure_filename(file.filename)
    upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(upload_path)

    # Import the task functions lazily to avoid circular imports
    from app.tasks.conversion import pdf_to_docx, pdf_to_excel, pdf_to_csv, pdf_to_image, image_to_pdf

    try:
        if target == 'docx':
            result_path = pdf_to_docx(upload_path)
        elif target == 'excel':
            result_path = pdf_to_excel(upload_path)
        elif target == 'csv':
            result_path = pdf_to_csv(upload_path)
        elif target == 'image':
            result_path = pdf_to_image(upload_path)  # returns comma‑separated image files
        elif target == 'pdf_from_images':
            # Expect a comma‑separated list of image filenames in form field 'images'
            images = request.form.get('images')
            if not images:
                abort(400, description='No image list provided')
            result_path = image_to_pdf(images)
        else:
            abort(400, description='Invalid target')
    except Exception as e:
        abort(500, description=str(e))

    current_app.logger.info('PDF conversion: target %s, input %s, output %s', target, upload_path, result_path)
    return send_file(result_path, as_attachment=True)


@pdf_toolkit.route('/editor', methods=['GET', 'POST'])
def editor():
    """PDF editor – upload a PDF and optionally submit JSON edit instructions.
    Currently the backend simply copies the file (placeholder for real editing)."""
    if request.method == 'POST':
        # Validate upload
        if 'file' not in request.files:
            abort(400, description='No file part in the request')
        file = request.files['file']
        if file.filename == '' or not file.filename.lower().endswith('.pdf'):
            abort(400, description='Please upload a PDF file')
        # Optional edits JSON (not used by placeholder task yet)
        edits = request.form.get('edits', '')
        filename = file.filename
        # Save uploaded PDF
        from werkzeug.utils import secure_filename
        from flask import current_app
        secure_name = secure_filename(filename)
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], secure_name)
        file.save(upload_path)
        # Call editing task synchronously
        from app.tasks.editor import edit_pdf_text
        result_path = edit_pdf_text.apply(args=[upload_path, edits]).get()
        current_app.logger.info('PDF edit: %s -> %s', upload_path, result_path)
        return send_file(result_path, as_attachment=True, download_name=os.path.basename(result_path))
    # GET – render editor UI
    return render_template('editor.html')

@pdf_toolkit.route('/organization')
def organization():
    return render_template('coming_soon.html', title='PDF Organization')

@pdf_toolkit.route('/ocr', methods=['GET', 'POST'])
def ocr():
    """OCR endpoint – upload an image or scanned PDF and get extracted text or searchable PDF.
    If the uploaded file is an image (png/jpg/jpeg), runs `ocr_image`.
    If it's a PDF, runs `ocr_pdf` to produce a searchable PDF.
    """
    if request.method == 'POST':
        if 'file' not in request.files:
            abort(400, description='No file part in the request')
        file = request.files['file']
        if file.filename == '':
            abort(400, description='No file selected')
        # Save upload
        from werkzeug.utils import secure_filename
        from flask import current_app
        secure_name = secure_filename(file.filename)
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], secure_name)
        file.save(upload_path)
        # Determine type by extension
        ext = os.path.splitext(secure_name)[1].lower()
        if ext in {'.png', '.jpg', '.jpeg', '.tif', '.tiff'}:
            # Image OCR
            from app.tasks.ocr import ocr_image
            text = ocr_image.apply(args=[upload_path]).get()
            # Render result page with extracted text
            return render_template('ocr_result.html', text=text, filename=secure_name)
        elif ext == '.pdf':
            # PDF OCR – produce searchable PDF
            from app.tasks.ocr import ocr_pdf
            result_path = ocr_pdf.apply(args=[upload_path]).get()
        current_app.logger.info('PDF OCR: %s -> %s', upload_path, result_path)
        return send_file(result_path, as_attachment=True, download_name=os.path.basename(result_path))
        else:
            abort(400, description='Unsupported file type for OCR')
    # GET – show upload form
    return render_template('ocr.html')

@pdf_toolkit.route('/security', methods=['GET', 'POST'])
def security():
    """PDF security – protect a PDF with a password or unlock a protected PDF.
    Users choose an action (protect or unlock) and provide a password.
    """
    if request.method == 'POST':
        action = request.form.get('action')
        password = request.form.get('password')
        if not password:
            abort(400, description='Password is required')
        if 'file' not in request.files:
            abort(400, description='No file part in the request')
        file = request.files['file']
        if file.filename == '' or not file.filename.lower().endswith('.pdf'):
            abort(400, description='Please upload a PDF file')
        from werkzeug.utils import secure_filename
        from flask import current_app
        secure_name = secure_filename(file.filename)
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], secure_name)
        file.save(upload_path)
        if action == 'protect':
            from app.tasks.security import protect_pdf
            result_path = protect_pdf.apply(args=[upload_path, password]).get()
        elif action == 'unlock':
            from app.tasks.security import unlock_pdf
            result_path = unlock_pdf.apply(args=[upload_path, password]).get()
        else:
            abort(400, description='Invalid action')
        current_app.logger.info('PDF security: %s - action %s -> %s', upload_path, action, result_path)
        return send_file(result_path, as_attachment=True, download_name=os.path.basename(result_path))
    # GET – render security UI form
    return render_template('security.html')

@pdf_toolkit.route('/ai', methods=['GET', 'POST'])
def ai():
    """AI helper page – accepts a prompt and returns Ollama's response."""
    if request.method == 'POST':
        prompt = request.form.get('prompt')
        if not prompt:
            abort(400, description='Prompt is required')
        # Call the Ollama chat task synchronously (inline execution)
        from app.tasks.ai import ollama_chat
        result = ollama_chat.apply(args=[prompt]).get()
        return render_template('ai.html', response=result, prompt=prompt)
    # GET – render empty form
    return render_template('ai.html')

@pdf_toolkit.route('/batch')
def batch():
    return render_template('coming_soon.html', title='Batch Processing')
