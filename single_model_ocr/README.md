# 🎯 Single-Model Invoice OCR

**OCR-Only approach: $0.03/invoice (40% cheaper than dual-model)**

## Quick Start

```bash
python3 test_single.py
```

## Architecture
```
PDF → Preprocess → Mistral OCR → Regex → JSON
      (free)      ($0.03)        (free)
```

## Test Results
- OCR Quality: 96%+ ✅
- Extraction Accuracy: 35% (basic fields only)
- Cost: $0.03 per invoice
- Best for: POC, testing, simple invoices

## Files
- `single_model_processor.py` - Main processor
- `test_single.py` - Quick test
- `RESULTS_SUMMARY.md` - Detailed test results
- `test_result_*.json` - Sample outputs

## Recommendation
✅ Great for POC/testing  
⚠️ Use dual-model ($0.05) for production accuracy
