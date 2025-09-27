import PyPDF2
import re
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def extract_text_from_pdf(pdf_path):
    text = ""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            if pdf_reader.is_encrypted:
                try:
                    pdf_reader.decrypt('')
                except:
                    return "Error: Encrypted PDF"
            
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        
        text = clean_text(text)
        return text
    except Exception as e:
        logger.error(f"PDF extraction error: {str(e)}")
        return ""


def extract_text_from_txt(txt_path):
    """Extract text from a TXT file"""
    try:
        with open(txt_path, 'r', encoding='utf-8') as file:
            text = file.read()
        

        text = clean_text(text)
        return text
    except UnicodeDecodeError:
        try:
            with open(txt_path, 'r', encoding='latin-1') as file:
                text = file.read()
            

            text = clean_text(text)
            return text
        except Exception as e:
            logger.error(f"Error reading TXT file with latin-1 encoding {txt_path}: {str(e)}")
            return "Error extracting text from TXT file."
    except Exception as e:
        logger.error(f"Error extracting text from TXT {txt_path}: {str(e)}")
        return "Error extracting text from TXT file."

def clean_text(text):
    """Clean and normalize extracted text"""

    text = re.sub(r'\n\s*\n', '\n\n', text)
    

    text = re.sub(r' +', ' ', text)
    

    text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
    
    return text.strip()
