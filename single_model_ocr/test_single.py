#!/usr/bin/env python3
"""
Quick test of single-model processor
"""

from single_model_processor import SingleModelProcessor
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import MISTRAL_API_KEY

def test_on_sample_invoices():
    """Test on invoices 2, 4, 5, 7"""
    
    processor = SingleModelProcessor(MISTRAL_API_KEY)
    
    print("="*70)
    print("🧪 TESTING SINGLE-MODEL PROCESSOR")
    print("   OCR Only (No LLM) - $0.03 per invoice")
    print("="*70)
    
    test_invoices = [2, 4, 5, 7]
    
    for num in test_invoices:
        pdf_path = f"../invoices/{num}.pdf"
        print(f"\n{'='*70}")
        print(f"Testing Invoice {num}")
        print(f"{'='*70}")
        
        result = processor.process_invoice(pdf_path)
        
        if result['status'] == 'success':
            data = result['data']
            
            print(f"\n✅ Extraction Results:")
            print(f"   Vendor: {data['vendor']['name']}")
            print(f"   ABN: {data['vendor']['abn']}")
            print(f"   Invoice #: {data['invoice_info']['invoice_number']}")
            print(f"   Date: {data['invoice_info']['invoice_date']}")
            print(f"   Total: ${data['financials']['total_amount']}")
            print(f"   OCR Text Length: {data['ocr_text_length']} chars")
            
            # Save result
            output_file = f"test_result_{num}.json"
            with open(output_file, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"\n   💾 Saved to: {output_file}")
        else:
            print(f"\n❌ Error: {result['error']}")
    
    # Summary
    print(f"\n{'='*70}")
    print("📊 TEST SUMMARY")
    print(f"{'='*70}")
    print(f"Total Tested: {len(test_invoices)}")
    print(f"Successful: {processor.stats['successful']}")
    print(f"Failed: {processor.stats['failed']}")
    print(f"Cost: ${processor.stats['ocr_calls'] * 0.03:.2f}")
    print(f"{'='*70}")


if __name__ == "__main__":
    test_on_sample_invoices()

