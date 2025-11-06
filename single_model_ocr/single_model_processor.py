#!/usr/bin/env python3
"""
Single-Model Invoice OCR Processor
Uses ONLY Mistral OCR (no chat model) with regex extraction
Cost: $0.03 per invoice (vs $0.05 for dual-model)
"""

from mistralai import Mistral, DocumentURLChunk
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
import cv2
import json
from pathlib import Path
import tempfile
import re
from datetime import datetime
import time

class ImagePreprocessor:
    """Image preprocessing to improve OCR quality"""
    
    @staticmethod
    def preprocess_pdf(pdf_path: Path) -> Path:
        """
        Convert PDF to enhanced image, then back to PDF
        """
        try:
            from pdf2image import convert_from_path
            
            # Convert to high-res image
            images = convert_from_path(str(pdf_path), dpi=300)
            enhanced_images = []
            
            for img in images:
                # Convert to grayscale
                if img.mode != 'L':
                    img = img.convert('L')
                
                # Enhance contrast
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(2.0)
                
                # Sharpen
                enhancer = ImageEnhance.Sharpness(img)
                img = enhancer.enhance(2.0)
                
                # Denoise
                img = img.filter(ImageFilter.MedianFilter(size=3))
                
                # Table enhancement with OpenCV
                img_array = np.array(img)
                horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
                vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
                
                h_lines = cv2.morphologyEx(img_array, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
                v_lines = cv2.morphologyEx(img_array, cv2.MORPH_OPEN, vertical_kernel, iterations=2)
                
                table_structure = cv2.addWeighted(h_lines, 0.5, v_lines, 0.5, 0.0)
                enhanced_array = cv2.addWeighted(img_array, 0.8, table_structure, 0.2, 0.0)
                
                img = Image.fromarray(enhanced_array)
                enhanced_images.append(img)
            
            # Save as PDF
            temp_pdf = Path(tempfile.gettempdir()) / f"enhanced_{pdf_path.name}"
            rgb_images = [img.convert('RGB') for img in enhanced_images]
            
            if len(rgb_images) == 1:
                rgb_images[0].save(temp_pdf, 'PDF', resolution=300.0)
            else:
                rgb_images[0].save(
                    temp_pdf, 'PDF', resolution=300.0,
                    save_all=True, append_images=rgb_images[1:]
                )
            
            return temp_pdf
            
        except Exception as e:
            print(f"⚠️  Preprocessing failed: {e}, using original PDF")
            return pdf_path


class RegexExtractor:
    """Extract invoice fields using regex patterns - NO LLM"""
    
    @staticmethod
    def extract_invoice_number(text: str) -> str:
        """Extract invoice number"""
        patterns = [
            r'Invoice\s*(?:No|Number|#)[:\s]*([A-Z0-9/-]+)',
            r'INV(?:OICE)?[:\s#-]*([A-Z0-9/-]+)',
            r'Tax\s*Invoice[:\s]*([A-Z0-9/-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    @staticmethod
    def extract_date(text: str) -> str:
        """Extract invoice date"""
        patterns = [
            r'Invoice\s*Date[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'Date[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                date_str = match.group(1)
                # Try to normalize to YYYY-MM-DD
                try:
                    from dateutil import parser
                    parsed = parser.parse(date_str, dayfirst=True)
                    return parsed.strftime('%Y-%m-%d')
                except:
                    return date_str
        return None
    
    @staticmethod
    def extract_total(text: str) -> float:
        """Extract total amount"""
        patterns = [
            r'Total\s*(?:Amount)?[:\s]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'Amount\s*Due[:\s]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'Balance[:\s]*\$?\s*([0-9,]+\.?\d{0,2})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    return float(amount_str)
                except:
                    pass
        return None
    
    @staticmethod
    def extract_abn(text: str) -> str:
        """Extract ABN"""
        pattern = r'ABN[:\s]*(\d{2}\s?\d{3}\s?\d{3}\s?\d{3})'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).replace(' ', '')
        return None
    
    @staticmethod
    def extract_vendor(text: str) -> str:
        """Extract vendor name - look for common Australian suppliers"""
        # Check first 500 chars for vendor name
        header = text[:500].upper()
        
        vendors = [
            'BUNNINGS', 'REECE', 'HOLCIM', 'BORAL', 
            'ACROW', 'OFFICEWORKS', 'BEDROCK', 'A.S. JAMES'
        ]
        
        for vendor in vendors:
            if vendor in header:
                return vendor
        
        # Fallback: Look for pattern like "Company Name Pty Ltd"
        pattern = r'([A-Z][A-Za-z\s&]+(?:PTY|Pty)\s+Ltd)'
        match = re.search(pattern, text[:500])
        if match:
            return match.group(1).strip()
        
        return None


class SingleModelProcessor:
    """Production processor using ONLY Mistral OCR (no chat model)"""
    
    def __init__(self, api_key: str):
        self.client = Mistral(api_key=api_key)
        self.preprocessor = ImagePreprocessor()
        self.extractor = RegexExtractor()
        
        self.stats = {
            'total_processed': 0,
            'successful': 0,
            'failed': 0,
            'ocr_calls': 0,
            'total_cost_usd': 0.0
        }
    
    def process_invoice(self, pdf_path: str) -> dict:
        """
        Process single invoice with ONLY OCR (no LLM)
        """
        pdf_path = Path(pdf_path)
        
        print(f"\n📄 Processing: {pdf_path.name}")
        
        try:
            # Step 1: Preprocess
            print("  [1/3] Preprocessing image...")
            enhanced_pdf = self.preprocessor.preprocess_pdf(pdf_path)
            
            # Step 2: OCR (ONLY API CALL)
            print("  [2/3] Running Mistral OCR...")
            ocr_text = self._run_ocr(enhanced_pdf)
            self.stats['ocr_calls'] += 1
            
            # Step 3: Regex extraction (NO LLM)
            print("  [3/3] Extracting data with regex...")
            extracted_data = self._extract_with_regex(ocr_text)
            
            # Add metadata
            extracted_data.update({
                'source_file': pdf_path.name,
                'processing_timestamp': datetime.now().isoformat(),
                'extraction_method': 'regex',
                'ocr_text_length': len(ocr_text)
            })
            
            self.stats['successful'] += 1
            self.stats['total_processed'] += 1
            
            print(f"✅ Success")
            return {'status': 'success', 'data': extracted_data}
            
        except Exception as e:
            self.stats['failed'] += 1
            self.stats['total_processed'] += 1
            print(f"❌ Failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'source_file': pdf_path.name
            }
    
    def _run_ocr(self, pdf_path: Path) -> str:
        """Run Mistral OCR and return text"""
        uploaded_file = self.client.files.upload(
            file={
                "file_name": pdf_path.stem,
                "content": pdf_path.read_bytes(),
            },
            purpose="ocr",
        )
        
        signed_url = self.client.files.get_signed_url(
            file_id=uploaded_file.id,
            expiry=1
        )
        
        ocr_response = self.client.ocr.process(
            document=DocumentURLChunk(document_url=signed_url.url),
            model="mistral-ocr-latest"
        )
        
        full_text = ""
        for page in ocr_response.pages:
            full_text += page.markdown + "\n\n"
        
        return full_text.strip()
    
    def _extract_with_regex(self, ocr_text: str) -> dict:
        """Extract fields using regex patterns (no LLM)"""
        return {
            'vendor': {
                'name': self.extractor.extract_vendor(ocr_text),
                'abn': self.extractor.extract_abn(ocr_text)
            },
            'invoice_info': {
                'invoice_number': self.extractor.extract_invoice_number(ocr_text),
                'invoice_date': self.extractor.extract_date(ocr_text)
            },
            'financials': {
                'total_amount': self.extractor.extract_total(ocr_text),
                'currency': 'AUD'
            },
            'raw_ocr_text': ocr_text[:1000] + "..." if len(ocr_text) > 1000 else ocr_text
        }
    
    def process_batch(self, invoice_dir: str, output_dir: str = "results"):
        """Process batch of invoices"""
        invoice_dir = Path(invoice_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        pdf_files = sorted(list(invoice_dir.glob("*.pdf")))
        total = len(pdf_files)
        
        print("="*70)
        print("🚀 SINGLE-MODEL PROCESSOR (OCR Only)")
        print(f"   Found {total} PDFs")
        print(f"   Strategy: Preprocess → OCR → Regex Extraction")
        print(f"   Cost: ${total * 0.03:.2f} (1 API call per invoice)")
        print("="*70)
        
        results = {}
        
        for i, pdf_path in enumerate(pdf_files, 1):
            print(f"\n[{i}/{total}]")
            result = self.process_invoice(pdf_path)
            results[pdf_path.name] = result
            
            # Save individual result
            if result['status'] == 'success':
                output_file = output_dir / f"{pdf_path.stem}_result.json"
                with open(output_file, 'w') as f:
                    json.dump(result['data'], f, indent=2)
            
            # Rate limiting
            if i < total:
                time.sleep(2)
            
            print(f"Progress: {(i/total)*100:.1f}%")
        
        # Calculate costs
        self.stats['total_cost_usd'] = self.stats['ocr_calls'] * 0.03
        
        # Save batch results
        batch_file = output_dir / f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(batch_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        # Print summary
        print("\n" + "="*70)
        print("📊 BATCH SUMMARY")
        print("="*70)
        print(f"Total Processed: {self.stats['total_processed']}")
        print(f"Successful: {self.stats['successful']}")
        print(f"Failed: {self.stats['failed']}")
        print(f"Success Rate: {(self.stats['successful']/max(self.stats['total_processed'],1))*100:.1f}%")
        print(f"\n💰 Cost: ${self.stats['total_cost_usd']:.2f}")
        print(f"   (OCR calls: {self.stats['ocr_calls']} × $0.03)")
        print(f"\n📁 Results saved to: {output_dir}/")
        print("="*70)
        
        return results


def main():
    """Test on sample invoices"""
    import sys
    from pathlib import Path
    
    # Add parent directory to path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config import MISTRAL_API_KEY
    
    processor = SingleModelProcessor(MISTRAL_API_KEY)
    
    # Test on a few invoices
    test_dir = input("\nEnter invoice directory (default: ../invoices): ").strip() or "../invoices"
    
    processor.process_batch(test_dir, output_dir="results")


if __name__ == "__main__":
    main()

