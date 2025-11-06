#!/usr/bin/env python3
"""
Production-Ready Invoice OCR Processor
- Universal preprocessing pipeline
- Smart error handling and retry logic
- Comprehensive logging
- Result validation
- Cost tracking
"""

from mistralai import Mistral, DocumentURLChunk
import json
from pathlib import Path
from config import MISTRAL_API_KEY
import tempfile
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
from datetime import datetime
import time
import logging
from typing import Optional, Dict, List

# Import prompts from main_enhanced
from main_enhanced import UniversalInvoiceProcessor


class ProductionInvoiceProcessor:
    """Production-grade invoice processor with preprocessing"""
    
    def __init__(self, api_key: str, log_dir: str = "logs"):
        self.client = Mistral(api_key=api_key)
        self.api_key = api_key
        self.base_processor = UniversalInvoiceProcessor(api_key)
        
        # Setup logging
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self._setup_logging()
        
        # Cost and stats tracking
        self.stats = {
            'total_processed': 0,
            'successful': 0,
            'failed': 0,
            'ocr_calls': 0,
            'chat_calls': 0,
            'preprocessing_count': 0,
            'total_cost_usd': 0.0,
            'start_time': None,
            'end_time': None
        }
    
    def _setup_logging(self):
        """Setup comprehensive logging"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = self.log_dir / f"invoice_processing_{timestamp}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)s | %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("="*70)
        self.logger.info("Production Invoice Processor Initialized")
        self.logger.info("="*70)
    
    def process_single_invoice(self, pdf_path: str, retry_count: int = 2) -> Dict:
        """
        Process single invoice with retry logic
        """
        pdf_path = Path(pdf_path)
        invoice_id = pdf_path.stem
        
        self.logger.info(f"Processing: {pdf_path.name}")
        
        for attempt in range(retry_count + 1):
            try:
                # Step 1: Universal preprocessing
                self.logger.info(f"  [1/4] Preprocessing image (Attempt {attempt + 1})")
                enhanced_pdf = self._preprocess_pdf(pdf_path)
                self.stats['preprocessing_count'] += 1
                
                # Step 2: OCR on enhanced version
                self.logger.info(f"  [2/4] Running OCR")
                ocr_text = self._run_ocr_with_retry(enhanced_pdf)
                self.stats['ocr_calls'] += 1
                
                # Step 3: Quality assessment
                quality_score = self._assess_quality(ocr_text)
                self.logger.info(f"  [3/4] OCR Quality: {quality_score:.1%}")
                
                # Step 4: Extract structured data (Universal - works for all formats)
                self.logger.info(f"  [4/4] Extracting structured data")
                structured_data = self.base_processor._universal_extraction(ocr_text)
                self.stats['chat_calls'] += 1
                
                # Add metadata
                structured_data.update({
                    'invoice_id': invoice_id,
                    'ocr_quality_score': quality_score,
                    'processing_timestamp': datetime.now().isoformat(),
                    'preprocessing_applied': True,
                    'attempt_number': attempt + 1
                })
                
                # Validate results
                validation = self._validate_extraction(structured_data)
                structured_data['validation'] = validation
                
                if validation['is_valid']:
                    self.stats['successful'] += 1
                    self.logger.info(f"✅ Success: {pdf_path.name} (Quality: {quality_score:.1%})")
                else:
                    self.logger.warning(f"⚠️  Validation issues: {validation['issues']}")
                    self.stats['successful'] += 1  # Still count as processed
                
                return {
                    'status': 'success',
                    'data': structured_data
                }
                
            except Exception as e:
                self.logger.error(f"❌ Attempt {attempt + 1} failed: {e}")
                
                if attempt < retry_count:
                    wait_time = 2 ** attempt  # Exponential backoff
                    self.logger.info(f"   Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    self.stats['failed'] += 1
                    return {
                        'status': 'error',
                        'invoice_id': invoice_id,
                        'error': str(e),
                        'attempts': attempt + 1
                    }
        
        return {'status': 'error', 'invoice_id': invoice_id, 'error': 'Max retries exceeded'}
    
    def _preprocess_pdf(self, pdf_path: Path) -> Path:
        """
        Universal preprocessing pipeline:
        1. Convert PDF to high-res images (300 DPI)
        2. Enhance contrast and sharpness
        3. Denoise
        4. Detect and enhance tables
        5. Convert back to PDF
        """
        try:
            from pdf2image import convert_from_path
            import cv2
            
            # Convert to images
            images = convert_from_path(str(pdf_path), dpi=300)
            enhanced_images = []
            
            for img in images:
                # Convert to grayscale
                if img.mode != 'L':
                    img = img.convert('L')
                
                # Enhance contrast (2x)
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(2.0)
                
                # Enhance sharpness (2x)
                enhancer = ImageEnhance.Sharpness(img)
                img = enhancer.enhance(2.0)
                
                # Denoise
                img = img.filter(ImageFilter.MedianFilter(size=3))
                
                # Table detection and enhancement
                img_array = np.array(img)
                
                # Detect horizontal and vertical lines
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
            self.logger.error(f"Preprocessing failed: {e}, using original PDF")
            return pdf_path
    
    def _run_ocr_with_retry(self, pdf_path: Path, max_retries: int = 3) -> str:
        """Run OCR with retry logic for API rate limits"""
        for attempt in range(max_retries):
            try:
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
                
            except Exception as e:
                if "429" in str(e) or "rate" in str(e).lower():
                    wait_time = (2 ** attempt) * 5  # 5s, 10s, 20s
                    self.logger.warning(f"Rate limit hit, waiting {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    raise
        
        raise Exception("OCR failed after max retries")
    
    def _assess_quality(self, ocr_text: str) -> float:
        """Assess OCR quality"""
        if not ocr_text or len(ocr_text) < 50:
            return 0.0
        
        pipe_ratio = ocr_text.count('|') / len(ocr_text)
        keywords = ['invoice', 'total', 'date', 'amount', 'gst', 'tax', 'abn']
        keyword_count = sum(1 for kw in keywords if kw.lower() in ocr_text.lower())
        keyword_score = keyword_count / len(keywords)
        unique_chars = len(set(ocr_text))
        char_diversity = min(unique_chars / 50, 1.0)
        
        quality = (1 - pipe_ratio) * 0.5 + keyword_score * 0.3 + char_diversity * 0.2
        return max(0.0, min(1.0, quality))
    
    def _calculate_confidence_score(self, data: Dict) -> float:
        """Calculate confidence score based on extracted fields (0.0 to 1.0)"""
        # Required fields for confidence calculation
        required_fields = [
            ('vendor', 'name'),
            ('invoice_info', 'invoice_number'),
            ('financials', 'total_amount')
        ]
        
        present_count = 0
        for keys in required_fields:
            value = data
            for key in keys:
                value = value.get(key) if isinstance(value, dict) else None
                if value is None:
                    break
            if value is not None:
                present_count += 1
        
        # Base score from required fields (0-75%)
        base_score = (present_count / len(required_fields)) * 0.75
        
        # Bonus for line items (up to 15%)
        line_items = data.get('line_items', []) or data.get('product_items', []) or data.get('material_items', [])
        if isinstance(line_items, list) and len(line_items) > 0:
            line_item_bonus = min(len(line_items) / 10, 1.0) * 0.15
        else:
            line_item_bonus = 0
        
        # Bonus for OCR quality (up to 10%)
        ocr_quality = data.get('ocr_quality_score', 0)
        ocr_bonus = ocr_quality * 0.10
        
        total_score = base_score + line_item_bonus + ocr_bonus
        return min(1.0, max(0.0, total_score))
    
    def _validate_extraction(self, data: Dict) -> Dict:
        """Validate extracted data quality"""
        issues = []
        warnings = []
        
        # Check critical fields
        vendor_name = data.get('vendor', {}).get('name')
        if not vendor_name:
            issues.append("Missing vendor name")
        
        invoice_number = data.get('invoice_info', {}).get('invoice_number')
        if not invoice_number:
            issues.append("Missing invoice number")
        
        total_amount = data.get('financials', {}).get('total_amount') or \
                      data.get('financials', {}).get('total_amount_inc_gst')
        if not total_amount:
            warnings.append("Missing total amount")
        
        # Count null fields
        def count_nulls(obj):
            if isinstance(obj, dict):
                return sum(1 if v is None else count_nulls(v) for v in obj.values())
            elif isinstance(obj, list):
                return sum(count_nulls(item) for item in obj)
            return 0
        
        null_count = count_nulls(data)
        if null_count > 15:
            warnings.append(f"High null count: {null_count} fields")
        
        # Check OCR quality
        quality_score = data.get('ocr_quality_score', 0)
        if quality_score < 0.5:
            warnings.append(f"Low OCR quality: {quality_score:.1%}")
        
        # Calculate confidence score
        confidence_score = self._calculate_confidence_score(data)
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'null_field_count': null_count,
            'completeness_score': max(0, 1 - (null_count / 30)),  # Assume 30 total fields
            'confidence_score': confidence_score
        }
    
    def process_batch(self, invoice_dir: str, output_dir: str = "results", 
                     rate_limit_delay: float = 2.0) -> Dict:
        """
        Process batch of invoices with progress tracking
        """
        invoice_dir = Path(invoice_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        # Get all PDF files
        pdf_files = sorted(list(invoice_dir.glob("*.pdf")))
        total = len(pdf_files)
        
        if total == 0:
            self.logger.error(f"No PDF files found in {invoice_dir}")
            return {'error': 'No files found'}
        
        self.logger.info(f"Found {total} invoices to process")
        self.stats['start_time'] = datetime.now()
        
        results = {}
        
        for i, pdf_path in enumerate(pdf_files, 1):
            self.stats['total_processed'] += 1
            
            self.logger.info(f"\n[{i}/{total}] Processing: {pdf_path.name}")
            
            # Process invoice
            result = self.process_single_invoice(pdf_path)
            results[pdf_path.name] = result
            
            # Save individual result
            if result['status'] == 'success':
                output_file = output_dir / f"{pdf_path.stem}_result.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result['data'], f, indent=2, ensure_ascii=False)
            
            # Rate limiting
            if i < total:
                time.sleep(rate_limit_delay)
            
            # Progress update
            progress = (i / total) * 100
            self.logger.info(f"Progress: {progress:.1f}% ({i}/{total})")
        
        self.stats['end_time'] = datetime.now()
        
        # Save batch results
        batch_file = output_dir / f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(batch_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        # Generate report
        report = self._generate_report()
        report_file = output_dir / f"processing_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        self.logger.info("\n" + "="*70)
        self.logger.info("BATCH PROCESSING COMPLETE")
        self.logger.info("="*70)
        self._print_report(report)
        
        return {
            'results': results,
            'report': report,
            'batch_file': str(batch_file),
            'report_file': str(report_file)
        }
    
    def _generate_report(self) -> Dict:
        """Generate processing report"""
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        # Cost calculation (estimates)
        ocr_cost = self.stats['ocr_calls'] * 0.03
        chat_cost = self.stats['chat_calls'] * 0.01
        total_cost = ocr_cost + chat_cost
        
        self.stats['total_cost_usd'] = round(total_cost, 2)
        
        return {
            'summary': {
                'total_invoices': self.stats['total_processed'],
                'successful': self.stats['successful'],
                'failed': self.stats['failed'],
                'success_rate': f"{(self.stats['successful'] / max(self.stats['total_processed'], 1)) * 100:.1f}%"
            },
            'api_usage': {
                'ocr_calls': self.stats['ocr_calls'],
                'chat_calls': self.stats['chat_calls'],
                'preprocessing_count': self.stats['preprocessing_count']
            },
            'cost_estimate': {
                'ocr_cost_usd': round(ocr_cost, 2),
                'chat_cost_usd': round(chat_cost, 2),
                'total_cost_usd': self.stats['total_cost_usd'],
                'cost_per_invoice_usd': round(total_cost / max(self.stats['total_processed'], 1), 4)
            },
            'performance': {
                'total_duration_seconds': round(duration, 2),
                'avg_time_per_invoice_seconds': round(duration / max(self.stats['total_processed'], 1), 2)
            },
            'timestamps': {
                'start': self.stats['start_time'].isoformat(),
                'end': self.stats['end_time'].isoformat()
            }
        }
    
    def _print_report(self, report: Dict):
        """Print formatted report"""
        self.logger.info(f"\n📊 Processing Summary:")
        self.logger.info(f"   Total: {report['summary']['total_invoices']}")
        self.logger.info(f"   Successful: {report['summary']['successful']}")
        self.logger.info(f"   Failed: {report['summary']['failed']}")
        self.logger.info(f"   Success Rate: {report['summary']['success_rate']}")
        
        self.logger.info(f"\n💰 Cost Estimate:")
        self.logger.info(f"   OCR Calls: {report['api_usage']['ocr_calls']} × $0.03 = ${report['cost_estimate']['ocr_cost_usd']}")
        self.logger.info(f"   Chat Calls: {report['api_usage']['chat_calls']} × $0.01 = ${report['cost_estimate']['chat_cost_usd']}")
        self.logger.info(f"   Total Cost: ${report['cost_estimate']['total_cost_usd']}")
        self.logger.info(f"   Per Invoice: ${report['cost_estimate']['cost_per_invoice_usd']}")
        
        self.logger.info(f"\n⏱️  Performance:")
        self.logger.info(f"   Duration: {report['performance']['total_duration_seconds']}s")
        self.logger.info(f"   Avg per Invoice: {report['performance']['avg_time_per_invoice_seconds']}s")


def main():
    """Main entry point"""
    import sys
    
    processor = ProductionInvoiceProcessor(MISTRAL_API_KEY)
    
    print("="*70)
    print("🚀 PRODUCTION INVOICE PROCESSOR")
    print("   Universal Preprocessing | Smart Retry | Cost Tracking")
    print("="*70)
    
    # Check if directory argument provided
    if len(sys.argv) > 1:
        invoice_dir = sys.argv[1]
    else:
        invoice_dir = input("\nEnter invoice directory (default: invoices): ").strip() or "invoices"
    
    processor.process_batch(invoice_dir, rate_limit_delay=2.0)


if __name__ == "__main__":
    main()

