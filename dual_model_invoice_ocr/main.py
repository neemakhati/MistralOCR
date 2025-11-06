from mistralai import Mistral, DocumentURLChunk
import google.generativeai as genai
import json
from pathlib import Path
from config import MISTRAL_API_KEY, GEMINI_API_KEY
import re

class DualModelInvoiceProcessor:
    def __init__(self, mistral_api_key: str, gemini_api_key: str):
        self.mistral_client = Mistral(api_key=mistral_api_key)
        genai.configure(api_key=gemini_api_key)
        self.gemini_model = genai.GenerativeModel('gemini-2.0-flash-lite-001')
    
    def process_invoice(self, file_path: str) -> dict:
        """
        Dual-model pipeline: Mistral OCR → Gemini preprocessing → Structured JSON
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        print(f"📄 Processing: {file_path.name}")
        
        # Step 1: Mistral OCR for text extraction
        ocr_text = self._extract_text_with_mistral(file_path)
        print("✅ Mistral OCR completed")
        
        # Step 2: Gemini for text preprocessing and cleaning
        processed_text = self._preprocess_with_gemini(ocr_text)
        print("✅ Gemini preprocessing completed")
        
        # Step 3: Final structured extraction with Gemini
        structured_data = self._extract_structured_data(processed_text)
        print("✅ Structured extraction completed")
        
        return structured_data
    
    def _extract_text_with_mistral(self, file_path: Path) -> str:
        """Extract text using Mistral OCR"""
        # Upload file to Mistral
        uploaded_file = self.mistral_client.files.upload(
            file={
                "file_name": file_path.stem,
                "content": file_path.read_bytes(),
            },
            purpose="ocr",
        )
        
        # Get signed URL for OCR processing
        signed_url = self.mistral_client.files.get_signed_url(
            file_id=uploaded_file.id, 
            expiry=1
        )
        
        # Perform OCR
        ocr_response = self.mistral_client.ocr.process(
            document=DocumentURLChunk(document_url=signed_url.url),
            model="mistral-ocr-latest"
        )
        
        # Extract text from all pages
        full_text = ""
        for page in ocr_response.pages:
            full_text += page.markdown + "\n\n"
        
        return full_text.strip()
    
    def _preprocess_with_gemini(self, ocr_text: str) -> str:
        """
        Use Gemini to clean and preprocess OCR text for better extraction
        """
        preprocessing_prompt = f"""
        You are an OCR text preprocessing specialist. Clean and organize this raw OCR text from an invoice for better data extraction.

        RAW OCR TEXT:
        {ocr_text}

        PREPROCESSING TASKS:

        1. **STRUCTURE IDENTIFICATION**:
           - Identify and label sections: Header, Vendor Info, Invoice Details, Line Items, Totals, Footer
           - Mark table boundaries clearly
           - Separate different logical sections with clear dividers

        2. **TEXT CLEANING**:
           - Fix obvious OCR errors in numbers and dates
           - Remove duplicate lines or text
           - Correct misread characters (e.g., '0' vs 'O', '1' vs 'I')
           - Standardize date formats

        3. **TABLE RECONSTRUCTION**:
           - Reconstruct broken table structures
           - Align columns properly
           - Identify header rows and data rows
           - Mark missing or unclear data with [UNSURE]

        4. **KEY INFORMATION HIGHLIGHTING**:
           - Clearly mark: VENDOR, INVOICE_NUMBER, DATES, TOTALS, LINE_ITEMS
           - Extract and list all monetary amounts found
           - Identify currency type

        5. **FORMAT STANDARDIZATION**:
           - Use consistent spacing and alignment
           - Remove unnecessary formatting artifacts
           - Preserve all original data content

        Return the cleaned and organized text ready for structured data extraction.
        Keep ALL original information, just organize it better.
        """

        response = self.gemini_model.generate_content(preprocessing_prompt)
        return response.text
    
    def _extract_structured_data(self, processed_text: str) -> dict:
        """
        Use Gemini for final structured data extraction from preprocessed text
        """
        extraction_prompt = f"""
        Extract structured invoice data from this preprocessed text and return as JSON.

        PREPROCESSED INVOICE TEXT:
        {processed_text}

        EXTRACT INTO THIS EXACT JSON STRUCTURE:
        {{
            "vendor": {{
                "name": "string",
                "address": "string",
                "email": "string",
                "phone": "string",
                "abn": "string"
            }},
            "invoice_info": {{
                "invoice_number": "string",
                "invoice_date": "YYYY-MM-DD",
                "due_date": "YYYY-MM-DD",
                "order_number": "string",
                "reference": "string",
                "payment_terms": "string"
            }},
            "financials": {{
                "subtotal": "number",
                "tax_amount": "number",
                "total_amount": "number",
                "currency": "string",
                "balance_due": "number"
            }},
            "line_items": [
                {{
                    "description": "string",
                    "quantity": "number",
                    "unit_price": "number",
                    "total": "number",
                    "unit_of_measure": "string"
                }}
            ],
            "bank_details": {{
                "account_name": "string",
                "bsb": "string",
                "account_number": "string",
                "bank_name": "string"
            }},
            "metadata": {{
                "processing_confidence": "number",
                "extraction_notes": "string"
            }}
        }}

        EXTRACTION RULES:
        1. Convert all amounts to numbers (remove $, commas)
        2. Format dates as YYYY-MM-DD
        3. For missing fields, use null or empty string
        4. Extract ALL line items found
        5. Default currency to AUD for Australian invoices
        6. Include bank details if available
        7. Add confidence score based on data clarity (0.0-1.0)

        Return ONLY valid JSON. No explanations.
        """

        response = self.gemini_model.generate_content(extraction_prompt)
        json_text = self._clean_json_response(response.text)
        return json.loads(json_text)
    
    def _clean_json_response(self, response: str) -> str:
        """Clean the response to ensure valid JSON"""
        cleaned = response.strip()
        
        # Remove markdown code blocks
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        elif cleaned.startswith('```'):
            cleaned = cleaned[3:]
        
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        
        cleaned = cleaned.strip()
        
        # Find the first { and last }
        start = cleaned.find('{')
        end = cleaned.rfind('}')
        
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start:end+1]
        
        # Fix common JSON issues
        cleaned = re.sub(r',\s*}', '}', cleaned)  # Remove trailing commas before }
        cleaned = re.sub(r',\s*]', ']', cleaned)  # Remove trailing commas before ]
        
        return cleaned.strip()


class AdvancedInvoiceAnalyzer:
    def __init__(self, gemini_api_key: str):
        genai.configure(api_key=gemini_api_key)
        self.gemini_model = genai.GenerativeModel('gemini-2.0-flash-lite-001')
    
    def analyze_invoice_quality(self, original_text: str, processed_text: str, extracted_data: dict) -> dict:
        """
        Use Gemini to analyze the quality of invoice processing
        """
        analysis_prompt = f"""
        Analyze the quality of this invoice processing pipeline:

        ORIGINAL OCR TEXT:
        {original_text[:2000]}...

        PREPROCESSED TEXT:
        {processed_text[:2000]}...

        EXTRACTED DATA:
        {json.dumps(extracted_data, indent=2)}

        Provide a quality analysis with:
        1. OCR Accuracy Score (0-100)
        2. Preprocessing Effectiveness
        3. Data Extraction Completeness
        4. Potential Issues Found
        5. Improvement Suggestions

        Return as JSON analysis.
        """

        try:
            response = self.gemini_model.generate_content(analysis_prompt)
            return json.loads(self._clean_json_response(response.text))
        except:
            return {"analysis": "Quality analysis failed"}
    
    def _clean_json_response(self, response: str) -> str:
        """Clean the response to ensure valid JSON"""
        cleaned = response.strip()
        
        # Remove markdown code blocks
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        elif cleaned.startswith('```'):
            cleaned = cleaned[3:]
        
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        
        return cleaned.strip()


def batch_process_invoices(file_paths: list, processor: DualModelInvoiceProcessor) -> dict:
    """Process multiple invoices"""
    results = {}
    
    for file_path in file_paths:
        try:
            print(f"\n📋 Processing: {file_path}")
            result = processor.process_invoice(file_path)
            results[str(file_path)] = {
                "status": "success",
                "data": result
            }
            print(f"✅ Success: {file_path}")
        except Exception as e:
            results[str(file_path)] = {
                "status": "error", 
                "error": str(e)
            }
            print(f"❌ Failed: {file_path} - {e}")
    
    return results


def save_results(data: dict, filename: str = "dual_model_results.json"):
    """Save results to JSON file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"💾 Results saved to: {filename}")


def display_dual_model_summary(data: dict, filename: str = ""):
    """Display summary of dual-model processing results"""
    if filename:
        print(f"\n📄 FILE: {filename}")
    
    print("="*70)
    print("🔄 DUAL-MODEL PROCESSING SUMMARY")
    print("="*70)
    
    if data.get('vendor', {}).get('name'):
        vendor = data['vendor']
        print(f"🏢 Vendor: {vendor.get('name', 'N/A')}")
        if vendor.get('abn'):
            print(f"📇 ABN: {vendor['abn']}")
    
    if data.get('invoice_info', {}).get('invoice_number'):
        info = data['invoice_info']
        print(f"📄 Invoice #: {info.get('invoice_number', 'N/A')}")
        print(f"📅 Date: {info.get('invoice_date', 'N/A')}")
        print(f"⏰ Due Date: {info.get('due_date', 'N/A')}")
    
    if data.get('financials', {}).get('total_amount'):
        financials = data['financials']
        currency = financials.get('currency', 'AUD')
        print(f"💰 Total: {financials.get('total_amount', 'N/A')} {currency}")
        print(f"🧾 Tax: {financials.get('tax_amount', 'N/A')} {currency}")
    
    line_items = data.get('line_items', [])
    print(f"📦 Line Items: {len(line_items)}")
    
    # Show first 2 items as sample
    for i, item in enumerate(line_items[:2], 1):
        desc = item.get('description', 'N/A')[:40] + "..." if len(item.get('description', '')) > 40 else item.get('description', 'N/A')
        print(f"   {i}. {desc}")
    
    if data.get('metadata', {}).get('processing_confidence'):
        confidence = data['metadata']['processing_confidence']
        print(f"🎯 Processing Confidence: {confidence}")
    
    if data.get('bank_details', {}).get('account_name'):
        bank = data['bank_details']
        print(f"🏦 Bank: {bank.get('bank_name', 'N/A')}")
    
    print("="*70)


def main():
    try:
        # Initialize dual-model processor
        processor = DualModelInvoiceProcessor(MISTRAL_API_KEY, GEMINI_API_KEY)
        
        print("🚀 DUAL-MODEL INVOICE PROCESSOR")
        print("   Mistral OCR → Gemini Preprocessing → Structured JSON")
        print()
        
        # Get file path from user
        file_input = input("Enter invoice file path (or folder for batch): ").strip()
        
        if not file_input:
            file_input = "invoice.pdf"
        
        file_path = Path(file_input)
        
        if file_path.is_file():
            # Single file processing
            result = processor.process_invoice(file_path)
            display_dual_model_summary(result, file_path.name)
            save_results(result, f"dual_model_{file_path.stem}_result.json")
            
        elif file_path.is_dir():
            # Batch processing
            pdf_files = list(file_path.glob("*.pdf"))
            if not pdf_files:
                print("❌ No PDF files found in directory")
                return
            
            print(f"🔄 Found {len(pdf_files)} PDF files for batch processing")
            results = batch_process_invoices(pdf_files, processor)
            
            # Display summaries
            successful = 0
            for file_path_str, result in results.items():
                if result["status"] == "success":
                    display_dual_model_summary(result["data"], Path(file_path_str).name)
                    successful += 1
                else:
                    print(f"\n❌ FAILED: {Path(file_path_str).name}")
                    print(f"   Error: {result['error']}")
            
            print(f"\n📊 BATCH SUMMARY: {successful}/{len(pdf_files)} successful")
            save_results(results, "dual_model_batch_results.json")
            
        else:
            print(f"❌ Path not found: {file_input}")
            
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()

