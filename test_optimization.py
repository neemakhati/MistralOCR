#!/usr/bin/env python3
"""
Test optimized dual-model processor on invoices 1-10
Compare with original results to measure improvements
"""

import json
import sys
import time
from pathlib import Path
from datetime import datetime

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent / "dual_model_production"))

from config import MISTRAL_API_KEY
from dual_model_production.enhanced_processor import EnhancedDualModelProcessor
from dual_model_production.main_production import ProductionInvoiceProcessor

print("="*90)
print("🚀 TESTING OPTIMIZED DUAL-MODEL PROCESSOR")
print("="*90)
print()

# Invoice files to process
invoice_files = [f"invoices/{i}.pdf" for i in range(1, 11)]

# Check which invoices exist
existing_invoices = []
for inv_file in invoice_files:
    if Path(inv_file).exists():
        existing_invoices.append(inv_file)

print(f"📄 Found {len(existing_invoices)} invoices to test")
print()

# Results storage
results = {
    "original": {},
    "optimized": {},
    "comparison": {}
}

# ============================================================================
# 1. TEST ORIGINAL DUAL-MODEL (for comparison baseline)
# ============================================================================
print("="*90)
print("1️⃣  ORIGINAL DUAL-MODEL PRODUCTION (Baseline)")
print("="*90)
print()

original_processor = ProductionInvoiceProcessor(api_key=MISTRAL_API_KEY)

for invoice_file in existing_invoices:
    invoice_name = Path(invoice_file).name
    print(f"📄 Processing {invoice_name} with ORIGINAL processor...")
    
    try:
        start_time = time.time()
        result = original_processor.process_single_invoice(invoice_file)
        elapsed = time.time() - start_time
        
        results["original"][invoice_name] = {
            "result": result,
            "processing_time": elapsed
        }
        
        # Quick stats
        if result.get('status') == 'success':
            data = result['data']
            validation = data.get('validation', {})
            print(f"   ✅ Success | Confidence: {validation.get('confidence_score', 0):.1%} | "
                  f"Nulls: {validation.get('null_field_count', 0)} | Time: {elapsed:.1f}s")
        else:
            print(f"   ❌ Failed: {result.get('error', 'Unknown error')[:60]}")
        
        time.sleep(2)  # Rate limiting
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)[:80]}")
        results["original"][invoice_name] = {"error": str(e)}

print()

# ============================================================================
# 2. TEST OPTIMIZED DUAL-MODEL
# ============================================================================
print("="*90)
print("2️⃣  OPTIMIZED DUAL-MODEL WITH ENHANCEMENTS")
print("="*90)
print()

# Import preprocessing functions from original processor
from dual_model_production.main_production import ProductionInvoiceProcessor as OrigProcessor

optimized_processor = EnhancedDualModelProcessor(api_key=MISTRAL_API_KEY)

for invoice_file in existing_invoices:
    invoice_name = Path(invoice_file).name
    print(f"📄 Processing {invoice_name} with OPTIMIZED processor...")
    
    try:
        start_time = time.time()
        
        # Step 1: Preprocess (using original preprocessing)
        orig_proc = OrigProcessor(api_key=MISTRAL_API_KEY)
        invoice_path = Path(invoice_file)
        preprocessed_image = orig_proc._preprocess_pdf(invoice_path)
        
        # Step 2: OCR
        ocr_text = orig_proc._run_ocr_with_retry(preprocessed_image)
        
        # Step 3: Quality assessment
        quality_score = orig_proc._assess_quality(ocr_text)
        
        # Step 4: Enhanced extraction with recovery
        structured_data = optimized_processor.extract_with_recovery(ocr_text)
        
        # Add metadata
        structured_data.update({
            'invoice_id': invoice_path.stem,
            'ocr_quality_score': quality_score,
            'processing_timestamp': datetime.now().isoformat(),
            'preprocessing_applied': True
        })
        
        # Validate
        validation = orig_proc._validate_extraction(structured_data)
        structured_data['validation'] = validation
        
        elapsed = time.time() - start_time
        
        results["optimized"][invoice_name] = {
            "result": {
                "status": "success",
                "data": structured_data
            },
            "processing_time": elapsed
        }
        
        # Quick stats
        print(f"   ✅ Success | Confidence: {validation.get('confidence_score', 0):.1%} | "
              f"Nulls: {validation.get('null_field_count', 0)} | Time: {elapsed:.1f}s")
        
        time.sleep(2)  # Rate limiting
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)[:80]}")
        results["optimized"][invoice_name] = {"error": str(e)}

print()

# ============================================================================
# 3. COMPARE RESULTS
# ============================================================================
print("="*90)
print("📊 COMPARISON ANALYSIS")
print("="*90)
print()

comparison_data = []

for invoice_name in existing_invoices:
    invoice_name = Path(invoice_name).name
    
    orig = results["original"].get(invoice_name, {})
    opt = results["optimized"].get(invoice_name, {})
    
    if 'error' in orig or 'error' in opt:
        continue
    
    if orig.get('result', {}).get('status') != 'success':
        continue
    if opt.get('result', {}).get('status') != 'success':
        continue
    
    orig_data = orig['result']['data']
    opt_data = opt['result']['data']
    
    orig_val = orig_data.get('validation', {})
    opt_val = opt_data.get('validation', {})
    
    comparison = {
        'invoice': invoice_name,
        'original': {
            'confidence': orig_val.get('confidence_score', 0),
            'completeness': orig_val.get('completeness_score', 0),
            'null_count': orig_val.get('null_field_count', 0),
            'time': orig.get('processing_time', 0)
        },
        'optimized': {
            'confidence': opt_val.get('confidence_score', 0),
            'completeness': opt_val.get('completeness_score', 0),
            'null_count': opt_val.get('null_field_count', 0),
            'time': opt.get('processing_time', 0)
        }
    }
    
    # Calculate improvements
    comparison['improvements'] = {
        'confidence_gain': comparison['optimized']['confidence'] - comparison['original']['confidence'],
        'completeness_gain': comparison['optimized']['completeness'] - comparison['original']['completeness'],
        'null_reduction': comparison['original']['null_count'] - comparison['optimized']['null_count'],
        'time_diff': comparison['optimized']['time'] - comparison['original']['time']
    }
    
    comparison_data.append(comparison)
    results["comparison"][invoice_name] = comparison

# Display comparison table
print("\n{:<12} {:<15} {:<15} {:<15} {:<12}".format(
    "Invoice", "Confidence", "Completeness", "Null Fields", "Time"
))
print("-" * 90)

for comp in comparison_data:
    inv = comp['invoice']
    
    # Original
    print("{:<12} {:<15} {:<15} {:<15} {:<12}".format(
        inv + " (Orig)",
        f"{comp['original']['confidence']:.1%}",
        f"{comp['original']['completeness']:.1%}",
        f"{comp['original']['null_count']}",
        f"{comp['original']['time']:.1f}s"
    ))
    
    # Optimized
    conf_change = "↑" if comp['improvements']['confidence_gain'] > 0 else ("↓" if comp['improvements']['confidence_gain'] < 0 else "→")
    comp_change = "↑" if comp['improvements']['completeness_gain'] > 0 else ("↓" if comp['improvements']['completeness_gain'] < 0 else "→")
    null_change = "↓" if comp['improvements']['null_reduction'] > 0 else ("↑" if comp['improvements']['null_reduction'] < 0 else "→")
    
    print("{:<12} {:<15} {:<15} {:<15} {:<12}".format(
        inv + " (Opt)",
        f"{comp['optimized']['confidence']:.1%} {conf_change}",
        f"{comp['optimized']['completeness']:.1%} {comp_change}",
        f"{comp['optimized']['null_count']} {null_change}",
        f"{comp['optimized']['time']:.1f}s"
    ))
    print()

# ============================================================================
# 4. AGGREGATE STATISTICS
# ============================================================================
print("="*90)
print("📈 AGGREGATE IMPROVEMENTS")
print("="*90)
print()

if comparison_data:
    avg_orig_conf = sum(c['original']['confidence'] for c in comparison_data) / len(comparison_data)
    avg_opt_conf = sum(c['optimized']['confidence'] for c in comparison_data) / len(comparison_data)
    
    avg_orig_comp = sum(c['original']['completeness'] for c in comparison_data) / len(comparison_data)
    avg_opt_comp = sum(c['optimized']['completeness'] for c in comparison_data) / len(comparison_data)
    
    avg_orig_nulls = sum(c['original']['null_count'] for c in comparison_data) / len(comparison_data)
    avg_opt_nulls = sum(c['optimized']['null_count'] for c in comparison_data) / len(comparison_data)
    
    avg_orig_time = sum(c['original']['time'] for c in comparison_data) / len(comparison_data)
    avg_opt_time = sum(c['optimized']['time'] for c in comparison_data) / len(comparison_data)
    
    print(f"📊 Tested on {len(comparison_data)} invoices:\n")
    
    print(f"{'Metric':<25} {'Original':<15} {'Optimized':<15} {'Change':<15}")
    print("-" * 75)
    print(f"{'Avg Confidence':<25} {avg_orig_conf:<15.1%} {avg_opt_conf:<15.1%} {(avg_opt_conf - avg_orig_conf):>+14.1%}")
    print(f"{'Avg Completeness':<25} {avg_orig_comp:<15.1%} {avg_opt_comp:<15.1%} {(avg_opt_comp - avg_orig_comp):>+14.1%}")
    print(f"{'Avg Null Fields':<25} {avg_orig_nulls:<15.1f} {avg_opt_nulls:<15.1f} {(avg_opt_nulls - avg_orig_nulls):>+14.1f}")
    print(f"{'Avg Processing Time':<25} {avg_orig_time:<15.1f}s {avg_opt_time:<15.1f}s {(avg_opt_time - avg_orig_time):>+14.1f}s")
    
    print("\n" + "="*90)
    print("🎯 OPTIMIZATION IMPACT")
    print("="*90)
    print()
    
    conf_improvement = ((avg_opt_conf - avg_orig_conf) / avg_orig_conf) * 100
    comp_improvement = ((avg_opt_comp - avg_orig_comp) / avg_orig_comp) * 100 if avg_orig_comp > 0 else 0
    null_reduction_pct = ((avg_orig_nulls - avg_opt_nulls) / avg_orig_nulls) * 100 if avg_orig_nulls > 0 else 0
    
    print(f"✅ Confidence improved by:    {conf_improvement:>+6.1f}%")
    print(f"✅ Completeness improved by:  {comp_improvement:>+6.1f}%")
    print(f"✅ Null fields reduced by:    {null_reduction_pct:>+6.1f}%")
    print(f"⏱️  Processing time changed:  {((avg_opt_time - avg_orig_time) / avg_orig_time * 100):>+6.1f}%")
    
    # ROI calculation
    original_cost = 0.04  # per invoice
    optimized_cost = 0.045  # per invoice (with recovery)
    cost_increase_pct = ((optimized_cost - original_cost) / original_cost) * 100
    
    total_improvement = (conf_improvement + comp_improvement + null_reduction_pct) / 3
    roi = total_improvement / cost_increase_pct
    
    print(f"\n💰 Cost increase:             {cost_increase_pct:>+6.1f}%")
    print(f"📈 Avg quality improvement:   {total_improvement:>+6.1f}%")
    print(f"🎯 ROI (quality/cost):        {roi:>6.1f}x")

# ============================================================================
# 5. SAVE RESULTS
# ============================================================================
print("\n" + "="*90)
print("💾 SAVING RESULTS")
print("="*90)
print()

# Save detailed results
output_file = "optimization_test_results.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False, default=str)

print(f"✅ Full results saved to: {output_file}")

# Save comparison summary
summary_file = "optimization_comparison_summary.json"
summary_data = {
    "test_date": datetime.now().isoformat(),
    "invoices_tested": len(comparison_data),
    "comparison": comparison_data
}

# Only add aggregate stats if we have comparison data
if comparison_data:
    summary_data["aggregate_stats"] = {
        "original": {
            "avg_confidence": avg_orig_conf,
            "avg_completeness": avg_orig_comp,
            "avg_null_count": avg_orig_nulls,
            "avg_time": avg_orig_time
        },
        "optimized": {
            "avg_confidence": avg_opt_conf,
            "avg_completeness": avg_opt_comp,
            "avg_null_count": avg_opt_nulls,
            "avg_time": avg_opt_time
        },
        "improvements": {
            "confidence_gain_pct": conf_improvement,
            "completeness_gain_pct": comp_improvement,
            "null_reduction_pct": null_reduction_pct,
            "roi": roi
        }
    }

with open(summary_file, 'w', encoding='utf-8') as f:
    json.dump(summary_data, f, indent=2, ensure_ascii=False, default=str)

print(f"✅ Summary saved to: {summary_file}")

print("\n" + "="*90)
print("🎉 OPTIMIZATION TEST COMPLETE!")
print("="*90)

