from celery import shared_task
from flask import current_app
import os, uuid, subprocess, shutil

@shared_task(bind=True)
def protect_pdf(self, pdf_path, password):
    """Password‑protect a PDF using PyPDF2.
    Returns path to protected PDF."""
    try:
        from PyPDF2 import PdfWriter, PdfReader
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.encrypt(user_pwd=password, owner_pwd=None, use_128bit=True)
        output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], f"{uuid.uuid4().hex}.pdf")
        with open(output_path, 'wb') as f:
            writer.write(f)
        return output_path
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)

@shared_task(bind=True)
def unlock_pdf(self, pdf_path, password):
    """Remove password protection from a PDF if password is correct.
    Returns path to unlocked PDF."""
    try:
        from PyPDF2 import PdfWriter, PdfReader
        reader = PdfReader(pdf_path)
        if reader.is_encrypted:
            reader.decrypt(password)
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], f"{uuid.uuid4().hex}.pdf")
        with open(output_path, 'wb') as f:
            writer.write(f)
        return output_path
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)
