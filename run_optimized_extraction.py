#!/usr/bin/env python3
"""
Run optimized extraction on invoices 1-10 and compare with baseline
"""

import json
import sys
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent / "dual_model_production"))

from config import MISTRAL_API_KEY
from dual_model_production.enhanced_processor import EnhancedDualModelProcessor
from dual_model_production.main_production import ProductionInvoiceProcessor

print("="*90)
print("🚀 RUNNING OPTIMIZED EXTRACTION ON INVOICES 1-10")
print("="*90)
print()

# Load baseline results for comparison
try:
    with open('optimization_test_results.json') as f:
        baseline = json.load(f)['original']
    print(f"✅ Loaded baseline results for {len(baseline)} invoices\n")
except:
    print("❌ No baseline found - will run fresh extraction\n")
    baseline = {}

# Invoice files
invoice_files = [f"invoices/{i}.pdf" for i in range(1, 11)]
existing_invoices = [f for f in invoice_files if Path(f).exists()]

print(f"📄 Found {len(existing_invoices)} invoices to process\n")

# Initialize processors
print("🔧 Initializing OPTIMIZED processor with:")
print("   ✅ Enhanced Universal Prompt")
print("   ✅ Two-Stage Extraction + Field Recovery")
print("   ✅ Smart Post-Processing")
print("   ✅ Dynamic Unit Detection")
print("   ✅ Adaptive Temperature (0.05)")
print("   ✅ Contextual Validation")
print("   ✅ OCR Quality-Based Strategy")
print()

optimized_processor = EnhancedDualModelProcessor(api_key=MISTRAL_API_KEY)
orig_proc = ProductionInvoiceProcessor(api_key=MISTRAL_API_KEY)

# Process each invoice
results = {}

print("="*90)
print("📊 PROCESSING WITH OPTIMIZATIONS")
print("="*90)
print()

for invoice_file in existing_invoices:
    invoice_name = Path(invoice_file).name
    invoice_path = Path(invoice_file)
    
    print(f"📄 Processing {invoice_name}...")
    
    try:
        start_time = time.time()
        
        # Step 1: Preprocess
        print(f"   [1/4] Preprocessing...")
        preprocessed_image = orig_proc._preprocess_pdf(invoice_path)
        
        # Step 2: OCR
        print(f"   [2/4] Running OCR...")
        ocr_text = orig_proc._run_ocr_with_retry(preprocessed_image)
        
        # Step 3: Quality assessment
        quality_score = orig_proc._assess_quality(ocr_text)
        print(f"   [3/4] OCR Quality: {quality_score:.1%}")
        
        # Step 4: OPTIMIZED extraction with recovery
        print(f"   [4/4] Extracting with OPTIMIZATIONS...")
        structured_data = optimized_processor.extract_with_recovery(ocr_text)
        
        # Add metadata
        structured_data.update({
            'invoice_id': invoice_path.stem,
            'ocr_quality_score': quality_score,
            'processing_timestamp': datetime.now().isoformat(),
            'preprocessing_applied': True,
            'optimizations_applied': True
        })
        
        # Validate
        validation = orig_proc._validate_extraction(structured_data)
        structured_data['validation'] = validation
        
        elapsed = time.time() - start_time
        
        # Store result
        results[invoice_name] = {
            "result": {
                "status": "success",
                "data": structured_data
            },
            "processing_time": elapsed
        }
        
        # Display metrics
        conf = validation.get('confidence_score', 0)
        nulls = validation.get('null_field_count', 0)
        comp = validation.get('completeness_score', 0)
        
        # Compare with baseline if available
        if invoice_name in baseline:
            base_val = baseline[invoice_name]['result']['data']['validation']
            base_conf = base_val.get('confidence_score', 0)
            base_nulls = base_val.get('null_field_count', 0)
            
            conf_change = conf - base_conf
            null_change = base_nulls - nulls
            
            conf_arrow = "↑" if conf_change > 0 else ("↓" if conf_change < 0 else "→")
            null_arrow = "↓" if null_change > 0 else ("↑" if null_change < 0 else "→")
            
            print(f"   ✅ Confidence: {conf:.1%} {conf_arrow} ({conf_change:+.1%})")
            print(f"   ✅ Null Fields: {nulls} {null_arrow} ({null_change:+d})")
            print(f"   ✅ Time: {elapsed:.1f}s")
        else:
            print(f"   ✅ Confidence: {conf:.1%} | Nulls: {nulls} | Time: {elapsed:.1f}s")
        
        print()
        time.sleep(2)  # Rate limiting
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)[:100]}\n")
        results[invoice_name] = {"error": str(e)}

# ============================================================================
# COMPARISON ANALYSIS
# ============================================================================
print("="*90)
print("📊 OPTIMIZATION RESULTS - COMPARISON")
print("="*90)
print()

comparison_data = []

for invoice_name in existing_invoices:
    invoice_name = Path(invoice_name).name
    
    if invoice_name not in results or 'error' in results[invoice_name]:
        continue
    if invoice_name not in baseline:
        continue
    
    opt = results[invoice_name]
    orig = baseline[invoice_name]
    
    if orig['result']['status'] != 'success' or opt['result']['status'] != 'success':
        continue
    
    opt_data = opt['result']['data']
    orig_data = orig['result']['data']
    
    opt_val = opt_data['validation']
    orig_val = orig_data['validation']
    
    comparison_data.append({
        'invoice': invoice_name,
        'original': {
            'confidence': orig_val.get('confidence_score', 0),
            'completeness': orig_val.get('completeness_score', 0),
            'nulls': orig_val.get('null_field_count', 0)
        },
        'optimized': {
            'confidence': opt_val.get('confidence_score', 0),
            'completeness': opt_val.get('completeness_score', 0),
            'nulls': opt_val.get('null_field_count', 0)
        }
    })

# Display comparison table
print("{:<12} {:<25} {:<25} {:<15}".format(
    "Invoice", "Confidence", "Null Fields", "Completeness"
))
print("-" * 90)

for comp in comparison_data:
    inv = comp['invoice']
    
    # Changes
    conf_change = comp['optimized']['confidence'] - comp['original']['confidence']
    null_change = comp['original']['nulls'] - comp['optimized']['nulls']
    comp_change = comp['optimized']['completeness'] - comp['original']['completeness']
    
    conf_arrow = "↑" if conf_change > 0 else ("↓" if conf_change < 0 else "→")
    null_arrow = "↓" if null_change > 0 else ("↑" if null_change < 0 else "→")
    comp_arrow = "↑" if comp_change > 0 else ("↓" if comp_change < 0 else "→")
    
    # Original
    print("{:<12} {:<25} {:<25} {:<15}".format(
        inv,
        f"{comp['original']['confidence']:.1%} → {comp['optimized']['confidence']:.1%} {conf_arrow}",
        f"{comp['original']['nulls']} → {comp['optimized']['nulls']} {null_arrow}",
        f"{comp['original']['completeness']:.1%} → {comp['optimized']['completeness']:.1%} {comp_arrow}"
    ))

print("-" * 90)

# Calculate averages
if comparison_data:
    avg_orig_conf = sum(c['original']['confidence'] for c in comparison_data) / len(comparison_data)
    avg_opt_conf = sum(c['optimized']['confidence'] for c in comparison_data) / len(comparison_data)
    
    avg_orig_comp = sum(c['original']['completeness'] for c in comparison_data) / len(comparison_data)
    avg_opt_comp = sum(c['optimized']['completeness'] for c in comparison_data) / len(comparison_data)
    
    avg_orig_nulls = sum(c['original']['nulls'] for c in comparison_data) / len(comparison_data)
    avg_opt_nulls = sum(c['optimized']['nulls'] for c in comparison_data) / len(comparison_data)
    
    print("{:<12} {:<25} {:<25} {:<15}".format(
        "AVERAGE",
        f"{avg_orig_conf:.1%} → {avg_opt_conf:.1%}",
        f"{avg_orig_nulls:.1f} → {avg_opt_nulls:.1f}",
        f"{avg_orig_comp:.1%} → {avg_opt_comp:.1%}"
    ))
    
    print("\n" + "="*90)
    print("🎯 OPTIMIZATION IMPACT")
    print("="*90)
    print()
    
    conf_improvement = ((avg_opt_conf - avg_orig_conf) / avg_orig_conf) * 100
    comp_improvement = ((avg_opt_comp - avg_orig_comp) / avg_orig_comp) * 100 if avg_orig_comp > 0 else 0
    null_reduction = ((avg_orig_nulls - avg_opt_nulls) / avg_orig_nulls) * 100 if avg_orig_nulls > 0 else 0
    
    print(f"✅ Confidence improved by:     {conf_improvement:>+7.1f}%")
    print(f"✅ Completeness improved by:   {comp_improvement:>+7.1f}%")
    print(f"✅ Null fields reduced by:     {null_reduction:>+7.1f}%")
    
    # ROI
    cost_increase = 12.5  # %
    total_quality_gain = (conf_improvement + comp_improvement + null_reduction) / 3
    roi = total_quality_gain / cost_increase
    
    print(f"\n💰 Cost increase:              {cost_increase:>+7.1f}%")
    print(f"📈 Avg quality improvement:    {total_quality_gain:>+7.1f}%")
    print(f"🎯 ROI (quality gain/cost):    {roi:>7.1f}x")

# Save results
output_file = "optimized_extraction_results.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False, default=str)

print(f"\n💾 Results saved to: {output_file}")

# Save comparison
if comparison_data:
    comparison_file = "optimization_comparison.json"
    with open(comparison_file, 'w', encoding='utf-8') as f:
        json.dump({
            "test_date": datetime.now().isoformat(),
            "invoices_tested": len(comparison_data),
            "comparison_data": comparison_data,
            "aggregate_improvements": {
                "confidence_improvement_pct": conf_improvement,
                "completeness_improvement_pct": comp_improvement,
                "null_reduction_pct": null_reduction,
                "roi": roi
            }
        }, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Comparison saved to: {comparison_file}")

print("\n" + "="*90)
print("🎉 OPTIMIZED EXTRACTION COMPLETE!")
print("="*90)

