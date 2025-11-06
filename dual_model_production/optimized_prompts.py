"""
Optimized prompts with few-shot learning and enhanced extraction rules
"""

def create_optimized_universal_prompt(ocr_text: str) -> str:
    """
    Enhanced universal prompt with:
    1. Few-shot examples
    2. Vendor-specific patterns
    3. Field prioritization
    4. Better null handling
    """
    return f"""
You are an expert Australian invoice data extraction AI with 95%+ accuracy.

## CRITICAL EXTRACTION RULES

### Priority 1: ALWAYS Extract These Fields
1. **vendor.name** - Look for company name at top of document
2. **invoice_number** - Labels: "Invoice No", "Invoice #", "Tax Invoice", alphanumeric codes
3. **invoice_date** - Format as YYYY-MM-DD
4. **total_amount** - Final amount including GST/tax (look for "TOTAL", "Amount Due", "Balance")
5. **financials.gst_amount** - 10% of subtotal in Australia
6. **line_items** - Extract ALL items with description, quantity, prices

### Priority 2: Extract If Visible
- vendor.abn (11 digits, format: XX XXX XXX XXX)
- vendor.address, phone, email
- customer details
- payment terms, bank details
- delivery information

### Australian-Specific Patterns
- ABN: Always 11 digits, may have spaces (e.g., "26 008 672 179")
- GST: 10% tax in Australia
- Dates: DD/MM/YYYY or DD-MM-YYYY format
- Currency: AUD (Australian Dollars)

## EXTRACTION EXAMPLES (Generic Patterns)

### Example 1: Vendor Information
```
Input: "[Company Name] A.B.N [11 digits with spaces]"
Output: {{"vendor": {{"name": "[Company Name]", "abn": "[11 digits]"}}}}
```

### Example 2: Line Item with Table Format
```
Input: "[Code] | [Description] | [Quantity] | [Unit] | [Unit Price] | [Total]"
Output: {{
  "line_items": [{{
    "product_code": "[Code]",
    "description": "[Description]",
    "quantity": [Quantity as number],
    "unit_of_measure": "[Unit]",
    "unit_price": [Unit Price as number],
    "total_price": [Total as number]
  }}]
}}
```

### Example 3: Financial Summary
```
Input: "Subtotal: $[amount]  GST/Tax: $[tax]  TOTAL: $[total]"
Output: {{
  "financials": {{
    "subtotal": [amount as number],
    "gst_amount": [tax as number],
    "total_amount": [total as number]
  }}
}}
```

## SMART NULL HANDLING

**DO NOT use null for:**
- Fields that can be calculated: If you see subtotal and GST, calculate total
- Fields with default values: currency="AUD" for Australian invoices
- Fields derivable from others: If you have full address, extract state/postcode

**USE null ONLY when:**
- Field genuinely doesn't exist in the document
- Text is unreadable/corrupted
- Field is explicitly marked as N/A or blank

## ADVANCED EXTRACTION TECHNIQUES

### Pattern Matching Priority:
1. **Tables**: Extract row-by-row for line items
2. **Headers**: Top 20% of document for vendor info
3. **Footers**: Bottom 20% for bank details, payment terms
4. **Middle sections**: Invoice details, customer info

### Dynamic Pattern Recognition:
- Detect invoice number formats from context (alphanumeric with /, -, or spaces)
- Identify docket/reference numbers (usually 6-8 digits)
- Recognize branch/location codes (often prefixed with #)
- Detect product codes (alphanumeric, often uppercase)
- Identify unit types from descriptions (M3, TONNE, HOURS, EA, etc.)

### Field-Specific Extraction:
- **Phone**: Match (XX) XXXX XXXX or XXXX XXX XXX formats
- **Email**: Match xxx@xxx.xxx patterns
- **ABN**: Match XX XXX XXX XXX (exactly 11 digits)
- **BSB**: Match XXX-XXX format (bank codes)
- **Dates**: Try DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD

## OCR TEXT TO ANALYZE

{ocr_text}

## OUTPUT FORMAT

Return COMPLETE JSON with ALL fields filled where possible:

{{
  "vendor": {{
    "name": "string (REQUIRED - extract from header)",
    "address": "string (full street address)",
    "phone": "string or array (all phone numbers found)",
    "email": "string or array (all emails found)",
    "abn": "string (11 digits, Australian Business Number)",
    "website": "string"
  }},
  "invoice_info": {{
    "invoice_number": "string (REQUIRED - alphanumeric ID)",
    "invoice_date": "YYYY-MM-DD (REQUIRED)",
    "due_date": "YYYY-MM-DD",
    "order_number": "string",
    "purchase_order": "string",
    "reference": "string",
    "account_number": "string"
  }},
  "customer_info": {{
    "name": "string (bill to / customer name)",
    "address": "string",
    "contact": "string or object (contact person)",
    "abn": "string"
  }},
  "financials": {{
    "subtotal": "number (REQUIRED - amount before tax)",
    "gst_amount": "number (REQUIRED - GST/tax amount)",
    "total_amount": "number (REQUIRED - final total)",
    "currency": "AUD",
    "amount_paid": "number",
    "balance_due": "number"
  }},
  "line_items": [
    {{
      "description": "string (REQUIRED)",
      "quantity": "number (REQUIRED if visible)",
      "unit_of_measure": "string (EA, M3, HOURS, etc.)",
      "unit_price": "number (ONLY if visible, never calculate)",
      "total_price": "number (REQUIRED)",
      "product_code": "string (SKU/item code)",
      "date": "YYYY-MM-DD (for dated items)"
    }}
  ],
  "delivery_info": {{
    "delivery_date": "YYYY-MM-DD",
    "delivery_address": "string",
    "docket_number": "string or array",
    "received_by": "string"
  }},
  "payment_terms": "string (e.g., 'Net 30 days', 'Due on receipt')",
  "bank_details": {{
    "account_name": "string",
    "bsb": "string (XXX-XXX format)",
    "account_number": "string",
    "bank_name": "string"
  }},
  "notes": ["array of additional important information"]
}}

## QUALITY CHECKLIST

Before returning, verify:
- ✅ vendor.name is extracted (not null)
- ✅ invoice_number is extracted (not null)
- ✅ total_amount is extracted (not null)
- ✅ At least one line_item is extracted
- ✅ No calculated values (only extracted values)
- ✅ All visible fields are captured
- ✅ Dates are in YYYY-MM-DD format
- ✅ Numbers don't have currency symbols or commas

Return ONLY the complete JSON object. Be thorough and precise.
"""


def create_field_recovery_prompt(ocr_text: str, missing_fields: list) -> str:
    """
    Secondary prompt to recover specific missing fields
    Use after initial extraction if critical fields are null
    """
    fields_str = ", ".join(missing_fields)
    
    return f"""
Your first extraction attempt missed these critical fields: {fields_str}

Please search the OCR text again VERY carefully for these specific fields.

SEARCH PATTERNS:
- **vendor name**: Look in first 5 lines, company name at top
- **invoice number**: Look for "Invoice", "Tax Invoice", "#", "No.", alphanumeric codes
- **total amount**: Look for "TOTAL", "Amount Due", "Balance", largest dollar amount
- **invoice date**: Look for "Date:", "Invoice Date:", DD/MM/YYYY patterns
- **abn**: Look for "ABN", "A.B.N", 11-digit numbers with/without spaces

OCR TEXT:
{ocr_text}

Return JSON with ONLY the missing fields:
{{
  "recovered_fields": {{
    // Only include fields from: {fields_str}
  }}
}}

If still not found after careful search, explain why in "extraction_notes".
"""

