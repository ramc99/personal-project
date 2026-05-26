from celery import shared_task
import os
import uuid
import shutil
from flask import current_app

# Example conversion using pdf2docx (PDF -> DOCX)
@shared_task(bind=True)
def pdf_to_docx(self, input_path):
    """Convert a PDF file to DOCX using pdf2docx.
    Returns the path to the generated DOCX file.
    """
    from pdf2docx import Converter
    output_filename = f"{uuid.uuid4().hex}.docx"
    output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], output_filename)
    try:
        cv = Converter(input_path)
        cv.convert(output_path, start=0, end=None)
        cv.close()
        return output_path

# -------------------------------------------------
# Additional conversion tasks
# -------------------------------------------------
@shared_task(bind=True)
def pdf_to_excel(self, input_path):
    """Convert PDF to XLSX (Excel) by extracting tables using pdfplumber."""
    import pandas as pd
    import pdfplumber
    import os, uuid
    from openpyxl import Workbook

    output_filename = f"{uuid.uuid4().hex}.xlsx"
    output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], output_filename)

    try:
        with pdfplumber.open(input_path) as pdf:
            tables = []
            for page in pdf.pages:
                tables += page.extract_tables()
        # Flatten tables into a DataFrame (concatenate vertically)
        dfs = [pd.DataFrame(table) for table in tables if table]
        if dfs:
            df_all = pd.concat(dfs, ignore_index=True)
        else:
            df_all = pd.DataFrame()
        # Save to Excel
        df_all.to_excel(output_path, index=False)
        return output_path
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)


@shared_task(bind=True)
def pdf_to_csv(self, input_path):
    """Convert PDF to CSV by extracting tables using pdfplumber."""
    import pandas as pd
    import pdfplumber
    import os, uuid

    output_filename = f"{uuid.uuid4().hex}.csv"
    output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], output_filename)

    try:
        with pdfplumber.open(input_path) as pdf:
            tables = []
            for page in pdf.pages:
                tables += page.extract_tables()
        dfs = [pd.DataFrame(table) for table in tables if table]
        if dfs:
            df_all = pd.concat(dfs, ignore_index=True)
        else:
            df_all = pd.DataFrame()
        df_all.to_csv(output_path, index=False)
        return output_path
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)


@shared_task(bind=True)
def pdf_to_image(self, input_path, fmt='png'):
    """Convert each page of a PDF to images (PNG or JPG) using pdf2image."""
    from pdf2image import convert_from_path
    import os, uuid

    # Convert PDF pages to PIL images
    images = convert_from_path(input_path, fmt=fmt)
    output_paths = []
    for i, img in enumerate(images, start=1):
        filename = f"{uuid.uuid4().hex}_{i}.{fmt}"
        out_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        img.save(out_path)
        output_paths.append(out_path)
    # Return a comma‑separated list of generated files
    return ','.join(output_paths)


@shared_task(bind=True)
def image_to_pdf(self, image_paths):
    """Combine one or more images into a single PDF file."""
    from PIL import Image
    import os, uuid

    # image_paths may be a comma‑separated string
    paths = image_paths.split(',')
    pil_images = [Image.open(p).convert('RGB') for p in paths]

    output_filename = f"{uuid.uuid4().hex}.pdf"
    output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], output_filename)

    try:
        pil_images[0].save(output_path, save_all=True, append_images=pil_images[1:])
        return output_path
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)


# NOTE: Additional conversion helpers (Word↔PDF, Excel↔PDF, PowerPoint↔PDF, HTML↔PDF, XML↔PDF)
# can be implemented using LibreOffice headless conversion via subprocess, e.g.:
# subprocess.check_call(['libreoffice', '--headless', '--convert-to', 'pdf', input_path, '--outdir', out_dir])

    except Exception as e:
        # Propagate error to celery result
        raise self.retry(exc=e, countdown=5, max_retries=2)
