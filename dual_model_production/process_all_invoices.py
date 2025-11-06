#!/usr/bin/env python3
"""
Process all 119 invoices with production pipeline
"""

from main_production import ProductionInvoiceProcessor
from config import MISTRAL_API_KEY
from pathlib import Path

def main():
    """Process all invoices in the invoices directory"""
    
    processor = ProductionInvoiceProcessor(MISTRAL_API_KEY)
    
    print("="*70)
    print("🚀 PRODUCTION BATCH PROCESSING")
    print("="*70)
    print("\n📋 Configuration:")
    print("   • Strategy: Universal Preprocessing (Quality Mode)")
    print("   • Input: invoices/ directory")
    print("   • Output: results/ directory")
    print("   • Rate Limit: 2 seconds between calls")
    print("   • Retry Logic: 2 attempts per invoice")
    print("   • Logging: logs/ directory")
    
    # Count files
    invoice_dir = Path("invoices")
    total_files = len(list(invoice_dir.glob("*.pdf")))
    
    print(f"\n📊 Found {total_files} PDF files")
    
    # Cost estimate
    estimated_cost = total_files * 0.05
    estimated_time_minutes = (total_files * 17) / 60
    
    print(f"\n💰 Estimated Cost: ${estimated_cost:.2f}")
    print(f"⏱️  Estimated Time: {estimated_time_minutes:.0f} minutes")
    
    response = input("\n▶️  Start processing? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        print("\n🏃 Starting batch processing...")
        print("   (You can monitor progress in logs/)")
        print()
        
        result = processor.process_batch(
            invoice_dir="invoices",
            output_dir="results",
            rate_limit_delay=2.0
        )
        
        print("\n" + "="*70)
        print("✅ BATCH PROCESSING COMPLETE")
        print("="*70)
        print(f"\n📁 Results saved to: results/")
        print(f"📊 Report: {result['report_file']}")
        print(f"📋 Batch results: {result['batch_file']}")
        
        # Show summary
        report = result['report']
        print(f"\n🎯 Final Summary:")
        print(f"   ✅ Successful: {report['summary']['successful']}/{report['summary']['total_invoices']}")
        print(f"   ❌ Failed: {report['summary']['failed']}")
        print(f"   💰 Total Cost: ${report['cost_estimate']['total_cost_usd']}")
        print(f"   ⏱️  Duration: {report['performance']['total_duration_seconds']/60:.1f} minutes")
        
    else:
        print("\n❌ Processing cancelled")

if __name__ == "__main__":
    main()

