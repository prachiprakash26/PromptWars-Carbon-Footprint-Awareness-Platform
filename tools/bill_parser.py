import re
import logging
from typing import Dict, Any, Optional
import PyPDF2

logger = logging.getLogger("bill_parser")

def extract_text_from_pdf(pdf_file_path_or_obj) -> str:
    """Extract all text from a PDF file."""
    text = ""
    try:
        reader = PyPDF2.PdfReader(pdf_file_path_or_obj)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        logger.info(f"Extracted {len(text)} characters from PDF.")
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}", exc_info=True)
    return text

def parse_electricity_bill(pdf_file_path_or_obj) -> Dict[str, Any]:
    """Parse electricity bill text to extract energy consumption (kWh) and amount.
    
    Returns:
    {
        "success": bool,
        "units_consumed": Optional[float],
        "bill_amount": Optional[float],
        "message": str
    }
    """
    text = extract_text_from_pdf(pdf_file_path_or_obj)
    
    if not text:
        return {
            "success": False,
            "units_consumed": None,
            "bill_amount": None,
            "message": "Unable to extract text from the PDF file. Make sure it is not a scanned image PDF."
        }
        
    # Initialize results
    units = None
    amount = None
    
    # 1. Search for Consumption / Units (kWh)
    # Common terms: 'units consumed', 'consumption', 'active energy', 'kwh', 'units: 340'
    units_patterns = [
        r"(?:consumption|units|kwh|energy\s+used|units\s+consumed)\D*?(\d+(?:\.\d+)?)\s*(?:kwh|units)?",
        r"(\d+(?:\.\d+)?)\s*(?:kwh|units\s+consumed)",
        r"(?:active\s+energy)\D*?(\d+(?:\.\d+)?)"
    ]
    
    # Let's search line by line (case insensitive)
    for pattern in units_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            # Take the first matched numeric value
            try:
                units = float(matches[0])
                break
            except ValueError:
                continue

    # 2. Search for Bill Amount
    # Common terms: 'total amount', 'amount due', 'net amount', 'total charges', 'amount payable', '₹ 2,500.00', '$123.45'
    amount_patterns = [
        r"(?:amount\s+due|amount\s+payable|total\s+amount|net\s+payable|total\s+charges|bill\s+amount)\D*?([$₹]?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?)",
        r"[$₹]\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)"
    ]
    
    for pattern in amount_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            # Clean up commas and currency symbols
            amount_str = matches[0]
            amount_str = re.sub(r"[^\d.]", "", amount_str)
            try:
                amount = float(amount_str)
                break
            except ValueError:
                continue
                
    # If regex failed but text exists, let's search for any decimal numbers that could represent totals
    # We provide a clean fallback message if we can't find anything
    if units is None or amount is None:
        message = "Partial details extracted. Please verify or input manually."
    else:
        message = "Successfully extracted billing details."
        
    return {
        "success": units is not None or amount is not None,
        "units_consumed": units,
        "bill_amount": amount,
        "message": message
    }
