from celery import shared_task
from flask import current_app
import os, uuid, subprocess

@shared_task(bind=True)
def ocr_image(self, image_path, lang='eng'):
    """Run OCR on an image using pytesseract.
    Returns extracted text string."""
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img, lang=lang)
        return text
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)

@shared_task(bind=True)
def ocr_pdf(self, pdf_path, lang='eng'):
    """Run OCR on a scanned PDF using ocrmypdf.
    Returns path to searchable PDF.
    """
    output_path = os.path.join(current_app.config['UPLOAD_FOLDER'], f"{uuid.uuid4().hex}.pdf")
    try:
        subprocess.check_call(['ocrmypdf', '--language', lang, pdf_path, output_path])
        return output_path
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)
