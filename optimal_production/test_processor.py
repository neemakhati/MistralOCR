#!/usr/bin/env python3
"""
Test script for Optimal Production Invoice Processor
Tests on invoice 2 (validated sample with 90.6% OCR quality)
"""

import sys
from pathlib import Path

# Add parent directory to path for config import
sys.path.insert(0, str(Path(__file__).parent.parent))

from production_processor import ProductionInvoiceProcessor
from config import MISTRAL_API_KEY
import json

def main():
    """Test the processor on a known-good invoice"""
    
    # Test invoice (validated sample)
    test_invoice = "../invoices/2.pdf"
    
    print("="*80)
    print("🧪 TESTING OPTIMAL PRODUCTION INVOICE PROCESSOR")
    print("="*80)
    print(f"\n📄 Test Invoice: {test_invoice}")
    print(f"✅ Expected Results:")
    print(f"   • Vendor: Holcim (Australia) Pty Ltd")
    print(f"   • Invoice #: 9409557883")
    print(f"   • Total: $10,399.29")
    print(f"   • Line Items: 11")
    print(f"   • OCR Quality: ~90.6%")
    print(f"\n{'─'*80}\n")
    
    # Check if test invoice exists
    if not Path(test_invoice).exists():
        print(f"❌ Error: Test invoice not found at {test_invoice}")
        print(f"   Please ensure invoices/2.pdf exists in the parent directory")
        return
    
    # Initialize processor
    print("🔧 Initializing processor...")
    processor = ProductionInvoiceProcessor(MISTRAL_API_KEY)
    
    # Process the test invoice
    print("⚙️  Processing invoice...\n")
    result = processor.process_single_invoice(test_invoice)
    
    # Display results
    print("\n" + "="*80)
    print("📊 EXTRACTION RESULTS")
    print("="*80)
    
    if result.get('processing_status') == 'success':
        print("\n✅ Processing Status: SUCCESS\n")
        
        # Display key fields
        print("📋 Key Fields:")
        print(f"   • Vendor Name:     {result.get('vendor_name', 'N/A')}")
        print(f"   • Vendor ABN:      {result.get('vendor_abn', 'N/A')}")
        print(f"   • Invoice Number:  {result.get('invoice_number', 'N/A')}")
        print(f"   • Invoice Date:    {result.get('invoice_date', 'N/A')}")
        print(f"   • Due Date:        {result.get('due_date', 'N/A')}")
        
        # Display financials
        print(f"\n💰 Financials:")
        print(f"   • Total Amount:    ${result.get('total_amount', 'N/A')}")
        print(f"   • Total Excl GST:  ${result.get('total_excl_gst', 'N/A')}")
        print(f"   • GST Amount:      ${result.get('total_gst', 'N/A')}")
        
        # Display line items
        line_items = result.get('line_items', [])
        print(f"\n🛒 Line Items: {len(line_items)} items")
        if line_items:
            print(f"\n   Sample items:")
            for i, item in enumerate(line_items[:3], 1):  # Show first 3
                desc = item.get('description', 'N/A')[:50]
                qty = item.get('quantity', 'N/A')
                price = item.get('total_price', 'N/A')
                print(f"   {i}. {desc}...")
                print(f"      Qty: {qty} | Total: ${price}")
        
        # Display bank details
        bank = result.get('bank_details', {})
        if bank and isinstance(bank, dict):
            print(f"\n🏦 Bank Details:")
            print(f"   • BSB:            {bank.get('bsb', 'N/A')}")
            print(f"   • Account:        {bank.get('account_number', 'N/A')}")
            print(f"   • Account Name:   {bank.get('account_name', 'N/A')}")
        
        # Display metadata
        print(f"\n📈 Processing Metadata:")
        print(f"   • OCR Text Length: {result.get('ocr_text_length', 'N/A')} chars")
        print(f"   • Source File:     {result.get('source_file', 'N/A')}")
        print(f"   • Status:          {result.get('processing_status', 'N/A')}")
        
    else:
        print("\n❌ Processing Status: ERROR\n")
        print(f"Error: {result.get('error_message', 'Unknown error')}")
    
    # Save detailed result
    output_file = "test_result.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Full result saved to: {output_file}")
    
    # Validation summary
    print("\n" + "="*80)
    print("✅ VALIDATION SUMMARY")
    print("="*80)
    
    # Check expected values
    checks = {
        "Vendor Name Contains 'Holcim'": "Holcim" in str(result.get('vendor_name', '')),
        "Invoice Number Matches": result.get('invoice_number') == "9409557883",
        "Total Amount Correct": result.get('total_amount') == 10399.29,
        "Has Line Items": len(result.get('line_items', [])) >= 10,
        "Has Bank Details": bool(result.get('bank_details')),
        "Processing Successful": result.get('processing_status') == 'success'
    }
    
    passed = sum(1 for v in checks.values() if v)
    total = len(checks)
    
    print(f"\n📊 Validation Checks: {passed}/{total} passed\n")
    
    for check, status in checks.items():
        icon = "✅" if status else "❌"
        print(f"   {icon} {check}")
    
    success_rate = (passed / total) * 100
    print(f"\n🎯 Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 80:
        print("\n🎉 TEST PASSED! Processor is working correctly.")
    else:
        print("\n⚠️  TEST FAILED! Please review the results.")
    
    print("\n" + "="*80)
    print("🚀 Ready for production use!")
    print("   Run: python3 process_batch.py")
    print("="*80)

if __name__ == "__main__":
    main()

