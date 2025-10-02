"""
Text Extractor Module
Handles extraction of text from various file formats: PDF, DOCX, TXT, MD
Implements Windows-compatible file handling with proper encoding
"""
import logging
from pathlib import Path
from typing import Dict, Any
import chardet

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    from docx import Document
except ImportError:
    Document = None

try:
    import markdown
except ImportError:
    markdown = None

class TextExtractor:
    """Extract text from various document formats"""
    
    def __init__(self):
        self.supported_formats = {
            '.pdf': self._extract_pdf,
            '.docx': self._extract_docx,
            '.txt': self._extract_txt,
            '.md': self._extract_md,
            '.markdown': self._extract_md
        }
        self.logger = logging.getLogger(__name__)
    
    def extract_text(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from file with metadata
        
        Args:
            file_path: Path to file for text extraction
            
        Returns:
            Dict containing extracted text and metadata
        """
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            file_ext = file_path.suffix.lower()
            
            if file_ext not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_ext}")
            
            # Extract text using appropriate method
            text = self.supported_formats[file_ext](file_path)
            
            # Prepare result with metadata
            result = {
                'text': text,
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'file_type': file_ext,
                'word_count': len(text.split()) if text else 0,
                'char_count': len(text) if text else 0
            }
            
            self.logger.info(f"Extracted {result['word_count']} words from {file_path.name}")
            return result
            
        except Exception as e:
            self.logger.error(f"Text extraction failed: {str(e)}")
            raise
    
    def _extract_pdf(self, file_path: Path) -> str:
        """Extract text from PDF file"""
        if pypdf is None:
            raise ImportError("pypdf not available. Install with: pip install pypdf")
        
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                    except Exception as e:
                        self.logger.warning(f"Failed to extract page {page_num}: {str(e)}")
                        continue
                        
        except Exception as e:
            raise RuntimeError(f"PDF extraction failed: {str(e)}")
        
        return self._clean_text(text)
    
    def _extract_docx(self, file_path: Path) -> str:
        """Extract text from DOCX file"""
        if Document is None:
            raise ImportError("python-docx not available. Install with: pip install python-docx")
        
        try:
            doc = Document(file_path)
            text = ""
            
            # Extract paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text += paragraph.text + "\n"
            
            # Extract tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text += " | ".join(row_text) + "\n"
                        
        except Exception as e:
            raise RuntimeError(f"DOCX extraction failed: {str(e)}")
        
        return self._clean_text(text)
    
    def _extract_txt(self, file_path: Path) -> str:
        """Extract text from TXT file with encoding detection"""
        try:
            # Detect encoding
            with open(file_path, 'rb') as file:
                raw_data = file.read()
                encoding_result = chardet.detect(raw_data)
                encoding = encoding_result.get('encoding', 'utf-8')
            
            # Read with detected encoding
            with open(file_path, 'r', encoding=encoding, errors='replace') as file:
                text = file.read()
                
        except Exception as e:
            # Fallback to UTF-8 with error handling
            try:
                with open(file_path, 'r', encoding='utf-8', errors='replace') as file:
                    text = file.read()
                    self.logger.warning(f"Used UTF-8 fallback for {file_path}")
            except Exception as fallback_error:
                raise RuntimeError(f"TXT extraction failed: {str(fallback_error)}")
        
        return self._clean_text(text)
    
    def _extract_md(self, file_path: Path) -> str:
        """Extract text from Markdown file"""
        if markdown is None:
            # Fallback to plain text if markdown library not available
            self.logger.warning("markdown library not available, treating as plain text")
            return self._extract_txt(file_path)
        
        try:
            # Read markdown file
            with open(file_path, 'r', encoding='utf-8', errors='replace') as file:
                md_content = file.read()
            
            # Convert to HTML then extract text
            html = markdown.markdown(md_content)
            
            # Simple HTML tag removal (basic implementation)
            import re
            text = re.sub(r'<[^>]+>', '', html)
            text = text.replace('&nbsp;', ' ')
            text = text.replace('&amp;', '&')
            text = text.replace('&lt;', '<')
            text = text.replace('&gt;', '>')
            
        except Exception as e:
            raise RuntimeError(f"Markdown extraction failed: {str(e)}")
        
        return self._clean_text(text)
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text while preserving Unicode characters"""
        if not text:
            return ""
        
        # Normalize line endings for Windows compatibility
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # CRITICAL FIX: Handle special Unicode characters properly
        # Replace problematic characters that cause Braille spacing issues
        text = text.replace('—', ' - ')  # Em dash to regular dash
        text = text.replace('–', ' - ')  # En dash to regular dash
        text = text.replace(''', "'")    # Smart quotes to regular quotes
        text = text.replace(''', "'")
        text = text.replace('"', '"')
        text = text.replace('"', '"')
        text = text.replace('…', '...')  # Ellipsis to three dots
        
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            cleaned_line = ' '.join(line.split())  # Remove extra spaces
            if cleaned_line:  # Skip empty lines
                cleaned_lines.append(cleaned_line)
        
        # Join with single newlines, preserve paragraph structure
        text = '\n'.join(cleaned_lines)
        
        # FIXED: Keep Unicode characters that are safe for Braille translation
        # Only remove control characters (0-31) except newlines and tabs
        cleaned_chars = []
        for char in text:
            char_code = ord(char)
            if char_code >= 32 or char in ['\n', '\t']:  # Keep printable and safe whitespace
                cleaned_chars.append(char)
        
        text = ''.join(cleaned_chars)
        
        return text.strip()
    
    def get_supported_formats(self) -> list:
        """Return list of supported file formats"""
        return list(self.supported_formats.keys())
    
    def validate_file(self, file_path: str) -> bool:
        """Validate if file can be processed"""
        try:
            file_path = Path(file_path)
            return (file_path.exists() and 
                   file_path.is_file() and 
                   file_path.suffix.lower() in self.supported_formats)
        except Exception:
            return False

# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    extractor = TextExtractor()
    print("Supported formats:", extractor.get_supported_formats())
    
    # Test with a sample file
    test_file = "test.txt"
    if extractor.validate_file(test_file):
        try:
            result = extractor.extract_text(test_file)
            print(f"Extracted {result['word_count']} words")
            print(f"First 200 chars: {result['text'][:200]}...")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"File {test_file} not found or not supported")
