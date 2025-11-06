#!/usr/bin/env python3
"""
Test production processor on a small batch
"""

from main_production import ProductionInvoiceProcessor
from config import MISTRAL_API_KEY
from pathlib import Path
import shutil

def test_small_batch():
    """Test on invoices 1, 2, 4 (known good and bad quality)"""
    
    # Create test directory
    test_dir = Path("test_invoices")
    test_dir.mkdir(exist_ok=True)
    
    # Copy test invoices
    test_files = ['1.pdf', '2.pdf', '4.pdf']
    for filename in test_files:
        src = Path(f"invoices/{filename}")
        if src.exists():
            shutil.copy(src, test_dir / filename)
    
    print("="*70)
    print("🧪 TESTING PRODUCTION PROCESSOR")
    print("   Processing 3 invoices (1, 2, 4)")
    print("="*70)
    
    # Process
    processor = ProductionInvoiceProcessor(MISTRAL_API_KEY)
    result = processor.process_batch(
        invoice_dir="test_invoices",
        output_dir="test_results",
        rate_limit_delay=3.0  # Slower for testing
    )
    
    print("\n" + "="*70)
    print("✅ TEST COMPLETE")
    print("="*70)
    print(f"\n📁 Results saved to: test_results/")
    print(f"📊 Report: {result['report_file']}")
    
    # Cleanup test directory
    # shutil.rmtree(test_dir)  # Uncomment to auto-clean
    
    return result

if __name__ == "__main__":
    test_small_batch()

