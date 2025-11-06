#!/usr/bin/env python3
"""
Extract invoices 1-5 using all three approaches and save results
"""

import json
import sys
from pathlib import Path
import time

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent / "dual_model_production"))
sys.path.insert(0, str(Path(__file__).parent / "optimal_production"))
sys.path.insert(0, str(Path(__file__).parent / "single_model_ocr"))

from config import MISTRAL_API_KEY

print("="*80)
print("🚀 EXTRACTING INVOICES 1-5 WITH ALL APPROACHES")
print("="*80)
print()

# Invoice files to process
invoice_files = [f"invoices/{i}.pdf" for i in range(1, 6)]

# Results storage
all_results = {
    "dual_model_production": {},
    "optimal_production": {},
    "single_model_ocr": {}
}

# ============================================================================
# 1. DUAL-MODEL PRODUCTION APPROACH
# ============================================================================
print("\n" + "="*80)
print("1️⃣  DUAL-MODEL PRODUCTION APPROACH ($0.04/invoice)")
print("="*80)

try:
    from dual_model_production.main_production import ProductionInvoiceProcessor
    
    dual_processor = ProductionInvoiceProcessor(api_key=MISTRAL_API_KEY)
    
    for invoice_file in invoice_files:
        invoice_name = Path(invoice_file).name
        print(f"\n📄 Processing {invoice_name}...")
        
        try:
            result = dual_processor.process_single_invoice(invoice_file)
            all_results["dual_model_production"][invoice_name] = result
            print(f"✅ Success: {invoice_name}")
            time.sleep(2)  # Rate limiting
        except Exception as e:
            print(f"❌ Error: {invoice_name} - {e}")
            all_results["dual_model_production"][invoice_name] = {
                "error": str(e),
                "status": "failed"
            }
    
    print(f"\n✅ Dual-Model Production: {len([r for r in all_results['dual_model_production'].values() if r.get('status') != 'failed'])}/5 successful")

except Exception as e:
    print(f"❌ Dual-Model Production failed to initialize: {e}")

# ============================================================================
# 2. OPTIMAL PRODUCTION APPROACH
# ============================================================================
print("\n" + "="*80)
print("2️⃣  OPTIMAL PRODUCTION APPROACH ($0.05/invoice)")
print("="*80)

try:
    from optimal_production.production_processor_corrected import CorrectedOptimalProcessor
    
    optimal_processor = CorrectedOptimalProcessor(mistral_api_key=MISTRAL_API_KEY)
    
    for invoice_file in invoice_files:
        invoice_name = Path(invoice_file).name
        print(f"\n📄 Processing {invoice_name}...")
        
        try:
            result = optimal_processor.process_single_invoice(invoice_file)
            all_results["optimal_production"][invoice_name] = result
            print(f"✅ Success: {invoice_name}")
            time.sleep(2)  # Rate limiting
        except Exception as e:
            print(f"❌ Error: {invoice_name} - {e}")
            all_results["optimal_production"][invoice_name] = {
                "error": str(e),
                "status": "failed"
            }
    
    print(f"\n✅ Optimal Production: {len([r for r in all_results['optimal_production'].values() if r.get('status') != 'failed'])}/5 successful")

except Exception as e:
    print(f"❌ Optimal Production failed to initialize: {e}")

# ============================================================================
# 3. SINGLE-MODEL OCR APPROACH
# ============================================================================
print("\n" + "="*80)
print("3️⃣  SINGLE-MODEL OCR APPROACH ($0.03/invoice)")
print("="*80)

try:
    from single_model_ocr.single_model_processor import SingleModelProcessor
    
    single_processor = SingleModelProcessor(api_key=MISTRAL_API_KEY)
    
    for invoice_file in invoice_files:
        invoice_name = Path(invoice_file).name
        print(f"\n📄 Processing {invoice_name}...")
        
        try:
            result = single_processor.process_invoice(invoice_file)
            all_results["single_model_ocr"][invoice_name] = result
            print(f"✅ Success: {invoice_name}")
            time.sleep(2)  # Rate limiting
        except Exception as e:
            print(f"❌ Error: {invoice_name} - {e}")
            all_results["single_model_ocr"][invoice_name] = {
                "error": str(e),
                "status": "failed"
            }
    
    print(f"\n✅ Single-Model OCR: {len([r for r in all_results['single_model_ocr'].values() if r.get('status') != 'failed'])}/5 successful")

except Exception as e:
    print(f"❌ Single-Model OCR failed to initialize: {e}")

# ============================================================================
# SAVE RESULTS
# ============================================================================
print("\n" + "="*80)
print("💾 SAVING RESULTS")
print("="*80)

# Save combined results
output_file = "invoices_1_5_all_approaches.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(all_results, f, indent=2, ensure_ascii=False)
print(f"✅ All results saved to: {output_file}")

# Save individual approach results
for approach, results in all_results.items():
    approach_file = f"invoices_1_5_{approach}.json"
    with open(approach_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"✅ {approach} results saved to: {approach_file}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "="*80)
print("📊 EXTRACTION SUMMARY")
print("="*80)

for approach in ["dual_model_production", "optimal_production", "single_model_ocr"]:
    results = all_results[approach]
    successful = len([r for r in results.values() if r.get('status') != 'failed' and 'error' not in r])
    total = len(results)
    print(f"\n{approach}:")
    print(f"  Success: {successful}/{total}")
    print(f"  Failed: {total - successful}/{total}")

print("\n" + "="*80)
print("🎉 COMPLETE!")
print("="*80)
print(f"\n📁 Results saved in:")
print(f"  - invoices_1_5_all_approaches.json (combined)")
print(f"  - invoices_1_5_dual_model_production.json")
print(f"  - invoices_1_5_optimal_production.json")
print(f"  - invoices_1_5_single_model_ocr.json")

