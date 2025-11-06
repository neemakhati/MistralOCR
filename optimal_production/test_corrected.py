#!/usr/bin/env python3
"""
Debug and test Corrected Optimal Production
Properly loads API key and extracts invoices 2, 4, 7
"""

import sys
import os
from pathlib import Path
import json

# Setup paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

# Load API key from environment
from dotenv import load_dotenv
load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")

if not MISTRAL_API_KEY:
    print("❌ ERROR: MISTRAL_API_KEY not found in environment variables")
    print("Please set it with: export MISTRAL_API_KEY='your-key-here'")
    sys.exit(1)

print(f"✅ API Key loaded: {MISTRAL_API_KEY[:10]}...{MISTRAL_API_KEY[-4:]}")

# Import processor
from production_processor_corrected import CorrectedOptimalProcessor

def main():
    """Test corrected optimal processor with proper debugging"""
    
    test_invoices = [
        "../invoices/2.pdf",
        "../invoices/4.pdf", 
        "../invoices/7.pdf"
    ]
    
    print("="*80)
    print("🐛 DEBUGGING CORRECTED OPTIMAL PRODUCTION")
    print("="*80)
    print(f"\n📄 Test invoices: 2.pdf, 4.pdf, 7.pdf")
    print(f"🔑 API Key: {'✅ Loaded' if MISTRAL_API_KEY else '❌ Missing'}")
    print(f"⏱️  Estimated time: 2-3 minutes")
    print(f"💰 Estimated cost: $0.15")
    print("\n" + "="*80 + "\n")
    
    # Initialize processor with proper API key
    print("🔧 Initializing Corrected Optimal Processor...")
    processor = CorrectedOptimalProcessor(MISTRAL_API_KEY)
    print("✅ Processor initialized\n")
    
    results = {}
    
    for i, invoice_path in enumerate(test_invoices, 1):
        invoice_name = Path(invoice_path).name
        print(f"\n{'='*80}")
        print(f"📄 [{i}/{len(test_invoices)}] Processing: {invoice_name}")
        print(f"{'='*80}")
        
        try:
            result = processor.process_single_invoice(invoice_path)
            results[invoice_name] = result
            
            if result.get('processing_status') == 'success':
                print(f"\n✅ SUCCESS!")
                print(f"\n📊 Extracted Data:")
                print(f"   • Vendor: {result.get('vendor_name', 'N/A')}")
                print(f"   • ABN: {result.get('vendor_abn', 'N/A')}")
                print(f"   • Invoice #: {result.get('invoice_number', 'N/A')}")
                print(f"   • Invoice Date: {result.get('invoice_date', 'N/A')}")
                print(f"   • Total: ${result.get('total_amount', 'N/A')}")
                
                line_items = result.get('line_items', [])
                if isinstance(line_items, list):
                    print(f"   • Line Items: {len(line_items)}")
                    if line_items:
                        print(f"\n   📦 Sample Line Items:")
                        for idx, item in enumerate(line_items[:3], 1):
                            desc = item.get('description', 'N/A')[:50]
                            qty = item.get('quantity', 'N/A')
                            total = item.get('total_price', item.get('total', 'N/A'))
                            print(f"      {idx}. {desc}...")
                            print(f"         Qty: {qty} | Total: ${total}")
                
                print(f"\n   • Confidence: {result.get('confidence_score', 0):.1%}")
                print(f"   • OCR Length: {result.get('ocr_text_length', 0)} chars")
            else:
                print(f"\n❌ FAILED")
                print(f"   Error: {result.get('error_message', 'Unknown error')}")
                
        except Exception as e:
            print(f"\n❌ EXCEPTION: {str(e)}")
            import traceback
            traceback.print_exc()
            results[invoice_name] = {
                'processing_status': 'error',
                'error_message': str(e)
            }
    
    # Save results
    output_file = "corrected_optimal_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    # Summary
    print("\n" + "="*80)
    print("📊 FINAL SUMMARY")
    print("="*80)
    
    successful = sum(1 for r in results.values() if r.get('processing_status') == 'success')
    failed = len(results) - successful
    
    print(f"\n✅ Successful: {successful}/{len(results)}")
    print(f"❌ Failed: {failed}/{len(results)}")
    print(f"📈 Success Rate: {successful/len(results)*100:.0f}%")
    
    if successful > 0:
        confidences = [r.get('confidence_score', 0) for r in results.values() if r.get('processing_status') == 'success']
        avg_confidence = sum(confidences) / len(confidences)
        print(f"🎯 Average Confidence: {avg_confidence:.1%}")
        
        # Calculate total extracted value
        totals = [r.get('total_amount', 0) for r in results.values() if r.get('processing_status') == 'success' and r.get('total_amount')]
        if totals:
            total_value = sum(totals)
            print(f"💰 Total Invoice Value: ${total_value:,.2f}")
    
    print(f"\n💾 Results saved to: {output_file}")
    
    print("\n" + "="*80)
    if successful == len(results):
        print("🎉 ALL TESTS PASSED! Corrected Optimal Production works perfectly!")
    elif successful > 0:
        print(f"⚠️  PARTIAL SUCCESS: {successful}/{len(results)} invoices processed")
    else:
        print("❌ ALL TESTS FAILED - Check API key and connectivity")
    print("="*80)
    
    return results

if __name__ == "__main__":
    try:
        results = main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Process interrupted by user")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()

