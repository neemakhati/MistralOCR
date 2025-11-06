#!/usr/bin/env python3
"""
Batch processing script for Optimal Production Invoice Processor
Processes all invoices in the invoices directory
"""

import sys
from pathlib import Path
import argparse

# Add parent directory to path for config import
sys.path.insert(0, str(Path(__file__).parent.parent))

from production_processor import ProductionInvoiceProcessor
from config import MISTRAL_API_KEY, INVOICE_DIRECTORY, DEFAULT_OUTPUT_FILE
import json

def main():
    """Main batch processing function"""
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Batch process invoices using Optimal Production Processor"
    )
    parser.add_argument(
        "--input-dir",
        default=INVOICE_DIRECTORY,
        help=f"Directory containing invoice PDFs (default: {INVOICE_DIRECTORY})"
    )
    parser.add_argument(
        "--output-file",
        default=DEFAULT_OUTPUT_FILE,
        help=f"Output JSON file for results (default: {DEFAULT_OUTPUT_FILE})"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of invoices to process (default: all)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Count invoices and estimate cost without processing"
    )
    
    args = parser.parse_args()
    
    # Get list of PDFs
    input_path = Path(args.input_dir)
    if not input_path.exists():
        print(f"❌ Error: Directory not found: {args.input_dir}")
        return
    
    pdf_files = list(input_path.glob("*.pdf"))
    
    if not pdf_files:
        print(f"❌ Error: No PDF files found in {args.input_dir}")
        return
    
    # Apply limit if specified
    if args.limit:
        pdf_files = pdf_files[:args.limit]
    
    # Calculate cost
    total_cost = len(pdf_files) * 0.05
    
    print("="*80)
    print("📦 BATCH INVOICE PROCESSING")
    print("="*80)
    print(f"\n📂 Input Directory: {args.input_dir}")
    print(f"📄 Invoices Found: {len(pdf_files)}")
    print(f"💰 Estimated Cost: ${total_cost:.2f}")
    print(f"📝 Output File: {args.output_file}")
    
    if args.limit:
        print(f"⚠️  Processing limited to first {args.limit} invoices")
    
    # Dry run mode
    if args.dry_run:
        print("\n🔍 DRY RUN MODE - No processing will occur\n")
        print("Invoices to be processed:")
        for i, pdf in enumerate(pdf_files, 1):
            print(f"   {i}. {pdf.name}")
        print(f"\n💰 Total cost: ${total_cost:.2f}")
        print("\nRun without --dry-run to process these invoices.")
        return
    
    # Confirm before processing
    print("\n" + "─"*80)
    response = input("\n⚠️  Proceed with processing? This will cost ~${:.2f} (y/N): ".format(total_cost))
    
    if response.lower() not in ['y', 'yes']:
        print("❌ Processing cancelled by user")
        return
    
    # Initialize processor
    print("\n🔧 Initializing processor...")
    processor = ProductionInvoiceProcessor(MISTRAL_API_KEY)
    
    # Process batch
    print("🚀 Starting batch processing...\n")
    results = processor.process_batch(args.input_dir, args.output_file)
    
    # Generate detailed report
    if results:
        print("\n" + "="*80)
        print("📊 DETAILED RESULTS")
        print("="*80)
        
        # Success/failure counts
        successful = [k for k, v in results.items() if v.get('processing_status') == 'success']
        failed = [k for k, v in results.items() if v.get('processing_status') == 'error']
        
        print(f"\n✅ Successfully Processed ({len(successful)}):")
        for filename in successful[:5]:  # Show first 5
            result = results[filename]
            vendor = result.get('vendor_name', 'N/A')[:30]
            invoice_no = result.get('invoice_number', 'N/A')
            total = result.get('total_amount', 'N/A')
            print(f"   • {filename}: {vendor} | Invoice: {invoice_no} | Total: ${total}")
        
        if len(successful) > 5:
            print(f"   ... and {len(successful) - 5} more")
        
        if failed:
            print(f"\n❌ Failed to Process ({len(failed)}):")
            for filename in failed:
                error = results[filename].get('error_message', 'Unknown error')
                print(f"   • {filename}: {error[:60]}...")
        
        # Statistics
        print(f"\n📈 Statistics:")
        
        # Calculate average line items for successful extractions
        line_items_counts = [
            len(v.get('line_items', [])) 
            for v in results.values() 
            if v.get('processing_status') == 'success'
        ]
        avg_line_items = sum(line_items_counts) / len(line_items_counts) if line_items_counts else 0
        
        # Calculate average OCR text length
        ocr_lengths = [
            v.get('ocr_text_length', 0)
            for v in results.values()
            if v.get('processing_status') == 'success'
        ]
        avg_ocr_length = sum(ocr_lengths) / len(ocr_lengths) if ocr_lengths else 0
        
        print(f"   • Average Line Items: {avg_line_items:.1f}")
        print(f"   • Average OCR Text Length: {avg_ocr_length:.0f} chars")
        
        # Vendor distribution
        vendors = {}
        for result in results.values():
            if result.get('processing_status') == 'success':
                vendor = result.get('vendor_name', 'Unknown')
                vendors[vendor] = vendors.get(vendor, 0) + 1
        
        if vendors:
            print(f"\n🏢 Vendor Distribution:")
            for vendor, count in sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:5]:
                vendor_name = vendor[:40] if vendor else "Unknown"
                print(f"   • {vendor_name}: {count} invoices")
        
        print("\n" + "="*80)
        print("✅ BATCH PROCESSING COMPLETE")
        print("="*80)
        print(f"\n📄 Results saved to: {args.output_file}")
        print(f"💰 Actual cost: ${len(results) * 0.05:.2f}")
        
        # Next steps
        print(f"\n🚀 Next Steps:")
        print(f"   1. Review results: cat {args.output_file}")
        print(f"   2. Check for failed invoices (if any)")
        print(f"   3. Integrate data into your accounting system")

if __name__ == "__main__":
    main()

