from mistralai import Mistral, DocumentURLChunk
import json
from pathlib import Path
from config import MISTRAL_API_KEY
import re

class UniversalInvoiceProcessor:
    def __init__(self, api_key: str):
        self.client = Mistral(api_key=api_key)
    
    def process_invoice(self, file_path: str) -> dict:
        """
        Universal invoice processing - works for ALL invoice formats
        No type detection - saves $0.01 per invoice
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        print(f"📄 Processing: {file_path.name}")
        
        # Step 1: Upload and OCR with Mistral
        uploaded_file = self.client.files.upload(
            file={
                "file_name": file_path.stem,
                "content": file_path.read_bytes(),
            },
            purpose="ocr",
        )
        
        signed_url = self.client.files.get_signed_url(
            file_id=uploaded_file.id, 
            expiry=1
        )
        
        print("🔍 Running Mistral OCR...")
        ocr_response = self.client.ocr.process(
            document=DocumentURLChunk(document_url=signed_url.url),
            model="mistral-ocr-latest"
        )
        
        # Step 2: Extract text
        ocr_text = self._extract_ocr_text(ocr_response)
        
        # Step 3: Universal extraction (works for all invoice formats)
        print("🔄 Extracting structured data...")
        structured_data = self._universal_extraction(ocr_text)
        
        return structured_data
    
    def _extract_ocr_text(self, ocr_response) -> str:
        """Extract and combine text from all OCR pages"""
        full_text = ""
        for page in ocr_response.pages:
            full_text += page.markdown + "\n\n"
        return full_text.strip()
    
    def _universal_extraction(self, ocr_text: str) -> dict:
        """
        Universal extraction that works for all invoice formats
        No type detection needed - saves $0.01 per invoice
        """
        prompt = self._create_universal_prompt(ocr_text)
        
        response = self.client.chat.complete(
            model="mistral-large-latest",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1
        )
        
        json_text = self._clean_json_response(response.choices[0].message.content)
        return json.loads(json_text)
    
    def _create_universal_prompt(self, ocr_text: str) -> str:
        """
        Universal prompt that works for ALL invoice formats
        Handles: Services, Construction, Retail, Hire/Rental, Materials, Utilities, and any other format
        """
        return f"""
        Extract ALL available data from this invoice with maximum accuracy.
        
        CRITICAL EXTRACTION RULES:
        1. Extract ONLY what is explicitly visible in the text
        2. Do NOT calculate or infer missing values
        3. If a field is not visible, set it to null
        4. For line items: extract description, quantity, unit_price, total_price ONLY if visible
        5. NEVER calculate unit_price from total/quantity or vice versa
        
        AUSTRALIAN INVOICE STANDARDS:
        - ABN: 11 digits (may have spaces)
        - GST: 10% tax in Australia
        - Date format: DD/MM/YYYY or DD-MM-YYYY preferred
        - Currency: AUD (Australian Dollars)
        
        INVOICE TEXT:
        {ocr_text}
        
        EXTRACT AS JSON WITH COMPLETE STRUCTURE:
        
        {{
            "vendor": {{
                "name": "string (full legal business name)",
                "address": "string (complete address)",
                "phone": "string or array of phone numbers",
                "email": "string or array of email addresses",
                "abn": "string (11 digits, Australian Business Number)",
                "website": "string"
            }},
            "invoice_info": {{
                "invoice_number": "string (alphanumeric ID)",
                "invoice_date": "YYYY-MM-DD",
                "due_date": "YYYY-MM-DD",
                "order_number": "string",
                "purchase_order": "string",
                "reference": "string",
                "account_number": "string"
            }},
            "customer_info": {{
                "name": "string",
                "address": "string",
                "contact": "string",
                "abn": "string"
            }},
            "financials": {{
                "subtotal": "number (amount before tax)",
                "gst_amount": "number (GST/tax amount)",
                "total_amount": "number (final total including tax)",
                "currency": "AUD",
                "amount_paid": "number",
                "balance_due": "number"
            }},
            "line_items": [
                {{
                    "description": "string (item/service description)",
                    "quantity": "number (if visible, otherwise null)",
                    "unit_of_measure": "string (e.g., M3, TONNE, EA, HOURS)",
                    "unit_price": "number (if visible, otherwise null)",
                    "total_price": "number (line total if visible)",
                    "product_code": "string (SKU/item code)",
                    "date": "YYYY-MM-DD (for deliveries/services)"
                }}
            ],
            "delivery_info": {{
                "delivery_date": "YYYY-MM-DD",
                "delivery_address": "string",
                "docket_number": "string",
                "received_by": "string"
            }},
            "payment_terms": "string (payment conditions, e.g., 'Net 30 days')",
            "bank_details": {{
                "account_name": "string",
                "bsb": "string (Australian bank code)",
                "account_number": "string",
                "bank_name": "string"
            }},
            "notes": ["array of additional notes or special conditions"]
        }}
        
        EXTRACTION GUIDELINES:
        - Be thorough: extract ALL visible information
        - Be precise: use exact values from the text
        - Be flexible: adapt to any invoice format (retail, services, materials, construction, utilities, medical, legal, etc.)
        - Be honest: use null for missing fields, don't guess or calculate
        
        Common invoice types this should handle:
        • Service invoices (consulting, testing, professional services)
        • Construction invoices (materials, concrete, aggregates)
        • Retail invoices (Bunnings, hardware stores, plumbing supplies)
        • Hire/Rental invoices (equipment, scaffolding)
        • Materials invoices (bulk materials, quarry products)
        • Utilities invoices (electricity, water, gas, telecommunications)
        • Professional services (legal, accounting, medical)
        • SaaS/Software invoices (subscriptions, licenses)
        • Transportation/Logistics invoices (freight, delivery)
        • Food/Restaurant invoices (catering, supplies)
        
        Return ONLY the JSON object with all extracted data.
        """
    
    def _clean_json_response(self, response: str) -> str:
        """Clean the response to ensure valid JSON"""
        cleaned = response.strip()
        
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        elif cleaned.startswith('```'):
            cleaned = cleaned[3:]
        
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        
        return cleaned.strip()


def batch_process_invoices(file_paths: list, processor: UniversalInvoiceProcessor) -> dict:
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


def display_enhanced_summary(data: dict, filename: str = ""):
    """Display enhanced summary of extraction"""
    if filename:
        print(f"\n📄 FILE: {filename}")
    
    print("="*70)
    print("🎯 UNIVERSAL EXTRACTION RESULTS")
    print("="*70)
    
    # Vendor
    vendor = data.get("vendor", {})
    print(f"\n🏢 VENDOR:")
    print(f"   Name: {vendor.get('name', 'N/A')}")
    print(f"   ABN: {vendor.get('abn', 'N/A')}")
    print(f"   Address: {vendor.get('address', 'N/A')}")
    
    # Invoice Info
    inv_info = data.get("invoice_info", {})
    print(f"\n📋 INVOICE:")
    print(f"   Number: {inv_info.get('invoice_number', 'N/A')}")
    print(f"   Date: {inv_info.get('invoice_date', 'N/A')}")
    print(f"   Due Date: {inv_info.get('due_date', 'N/A')}")
    
    # Financials
    financials = data.get("financials", {})
    print(f"\n💰 FINANCIALS:")
    print(f"   Subtotal: ${financials.get('subtotal', 0):.2f}")
    print(f"   GST: ${financials.get('gst_amount', 0):.2f}")
    print(f"   Total: ${financials.get('total_amount', 0):.2f}")
    
    # Line Items
    line_items = data.get("line_items", [])
    if line_items:
        print(f"\n📦 LINE ITEMS ({len(line_items)} items):")
        for i, item in enumerate(line_items[:5], 1):  # Show first 5
            desc = item.get('description', 'N/A')[:50]
            qty = item.get('quantity', 'N/A')
            price = item.get('total_price', 'N/A')
            print(f"   {i}. {desc}... | Qty: {qty} | Total: ${price}")
        if len(line_items) > 5:
            print(f"   ... and {len(line_items) - 5} more items")
    
    # Payment Terms
    payment_terms = data.get("payment_terms")
    if payment_terms:
        print(f"\n💳 PAYMENT TERMS: {payment_terms}")
    
    # Bank Details
    bank = data.get("bank_details", {})
    if bank.get('account_number'):
        print(f"\n🏦 BANK DETAILS:")
        print(f"   BSB: {bank.get('bsb', 'N/A')}")
        print(f"   Account: {bank.get('account_number', 'N/A')}")
        print(f"   Name: {bank.get('account_name', 'N/A')}")
    
    print("="*70)


def main():
    try:
        # Initialize universal processor
        processor = UniversalInvoiceProcessor(MISTRAL_API_KEY)
        
        print("🚀 UNIVERSAL INVOICE PROCESSOR")
        print("   Works for ALL invoice formats - No type detection needed")
        print("   Cost: $0.04 per invoice (OCR + Extraction)")
        print()
        
        # Get file path
        file_input = input("Enter invoice file path (or folder for batch): ").strip()
        if not file_input:
            file_input = "invoice.pdf"
        
        file_path = Path(file_input)
        
        if file_path.is_file():
            # Single file processing
            result = processor.process_invoice(file_path)
            display_enhanced_summary(result, file_path.name)
            
            # Save results
            output_file = f"enhanced_{file_path.stem}_result.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"💾 Full results saved to: {output_file}")
            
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
                    display_enhanced_summary(result["data"], Path(file_path_str).name)
                    successful += 1
                else:
                    print(f"\n❌ FAILED: {Path(file_path_str).name}")
                    print(f"   Error: {result['error']}")
            
            print(f"\n📊 BATCH SUMMARY: {successful}/{len(pdf_files)} successful")
            
            # Save batch results
            with open("enhanced_batch_results.json", 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print("💾 Batch results saved to: enhanced_batch_results.json")
            
        else:
            print(f"❌ Path not found: {file_input}")
            
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
