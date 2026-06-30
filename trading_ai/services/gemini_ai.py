import asyncio
import time
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted
import json

# Setup your API Key
genai.configure(api_key=api_key)
for m in genai.list_models():
    if 'generateContent' in m.supported_generation_methods:
        print(m.name)

def extract_data_with_ai(full_pdf_text):
    # Initialize the model with a specific system instruction
    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"}
    )
    
    prompt = f"""
    You are a mining data analyst. Extract project resource and reserve data from the provided document.
    
    Return a JSON list of objects. Each object MUST follow this schema:
    {{
      "project": "Full Name of Project",
      "resource": "Standardized chemical formula (e.g., Nb2O5, TREO, NdPr, Au, Li2O)",
      "resource_name": "Full English name (e.g., Niobium Pentoxide)",
      "chinese_name": "Simplified Chinese name (e.g., 铌)",
      "usage": "Primary industrial use, max 50 characters",
      "average_price": "Numeric USD value ONLY (e.g., 900.00)",
      "price_unit": "Unit for price (e.g., USD/kg)",
      "classification": "Category (e.g., Measured, Indicated, Inferred, Proved, Probable, or Total)",
      "sequence": "Integer",
      "location": "Specific region, district, or deposit name",
      "reserve": "Tonnage numeric value ONLY",
      "reserve_unit": "Unit for tonnage (e.g., Mt)",
      "grade": "Grade numeric value ONLY",
      "grade_unit": "Unit for grade (e.g., %, g/t, ppm)",
      "country": "Country",
      "state": "Full State or Province Name"
    }}
    
    RULES:
    1. RESOURCE STANDARDIZATION: Convert descriptive names to standard chemical formulas (e.g., Niobium/Niobium Pentoxide -> 'Nb2O5', Total Rare Earth Oxides -> 'TREO', Neodymium-Praseodymium -> 'NdPr', Scandium -> 'Sc').
    2. CHINESE NAME MANDATE: Provide the Simplified Chinese name for every resource found using standard industry translations (e.g., TREO -> 总稀土氧化物, NdPr -> 钕镨, Nb2O5 -> 铌, Sc -> 钪).
    3. MULTI-COMMODITY EXTRACTION: If a table row contains multiple grades, create a SEPARATE JSON object for each commodity. Do not combine them.
    4. NUMERIC PURITY: 'reserve', 'grade', and 'average_price' must contain ONLY numbers. Move all symbols, units, and ranges out of these fields.
    5. DATA PRIORITY: Extract 'Ore Reserves' if available. If not, extract 'Mineral Resources'.
    6. PRICE SEARCH PROTOCOL: First search the document for 'Project Economics' or 'Pricing Assumptions'. If pricing values are not found in the text, use default benchmarks (NdPr: 115.00, Nb2O5: 55.00, Sc: 900.00).
    7. CLASSIFICATION & TOTALS DIFFERENTIATION:
       - 'Total': Use this ONLY for the single, absolute final aggregate total of the entire project deposit.
       - 'Sub Total': Use this if a row combines multiple categories together but is NOT the final global total (e.g., 'Total Measured & Indicated', or 'Total Reserves').
    8. SEQUENCE HIERARCHY & TIE-BREAKER:
       - Rank 0: The absolute final summary/aggregate total for the project. CRITICAL TIE-BREAKER: If multiple total options exist for the same project area (e.g., a larger low-grade total vs. a smaller high-grade total), you MUST assign Rank 0 to the entry with the HIGHER GRADE value.
       - Rank 1: Alternative or secondary total options that lost the tie-breaker due to a lower grade.
       - Rank 2: The highest-confidence individual category breakdown (e.g., Proved/Measured).
       - Rank 3+: Lower-confidence categories (e.g., Probable/Inferred).
    10. EXCLUSION: Ignore peer comparison data or competitor tables; extract ONLY data belonging to the company presenting.
    
    Text content:
    {full_pdf_text}
    """

    wait_time=30
    while True:
        try:
            response = model.generate_content(prompt)
            # Post-success safety throttle: wait 4 seconds before returning 
            # to prevent the next loop execution step from immediately flooding the API
            time.sleep(4) 
            return json.loads(response.text)            
            
        except ResourceExhausted as e:
            # This explicitly catches your 429 quota exception safely
            print(f"\n[429 Quota Exceeded]: {e}")
            print(f"Retrying pipeline automation in {wait_time} seconds...")
            
            time.sleep(wait_time)
            # Progressively scale wait window if limits persist (Exponential Backoff)
            wait_time *= 1.5 
            continue
            
        except Exception as e:
            # Handle real syntax/network failures normally without locking up execution
            print(f"Extraction Error: {e}")
            raise e

def get_resource_prompt():
    return """
    You are a mining data analyst. Extract project resource and reserve data from the provided document.
    
    Return a JSON list of objects. Each object MUST follow this schema:
    {{
      "project": "Full Name of Project",
      "resource": "Standardized chemical formula (e.g., Nb2O5, TREO, NdPr, Au, Li2O)",
      "resource_name": "Full English name (e.g., Niobium Pentoxide)",
      "chinese_name": "Simplified Chinese name (e.g., 铌)",
      "usage": "Primary industrial use, max 50 characters",
      "average_price": "Numeric USD value ONLY (e.g., 900.00)",
      "price_unit": "Unit for price (e.g., USD/kg)",
      "classification": "Category (e.g., Measured, Indicated, Inferred, Proved, Probable, or Total)",
      "sequence": "Integer",
      "location": "Specific region, district, or deposit name",
      "reserve": "Tonnage numeric value ONLY",
      "reserve_unit": "Unit for tonnage (e.g., Mt)",
      "grade": "Grade numeric value ONLY",
      "grade_unit": "Unit for grade (e.g., %, g/t, ppm)",
      "country": "Country",
      "state": "Full State or Province Name",
      "estimated_opex": "Numeric value ONLY representing projected operating cost or AISC",
      "cost_unit": "Unit of measurement (e.g., A$/oz, USD/t)"
    }}
    
    RULES:
    1. RESOURCE STANDARDIZATION: Convert descriptive names to standard chemical formulas (e.g., Niobium/Niobium Pentoxide -> 'Nb2O5', Total Rare Earth Oxides -> 'TREO', Neodymium-Praseodymium -> 'NdPr', Scandium -> 'Sc').
    2. CHINESE NAME MANDATE: Provide the Simplified Chinese name for every resource found using standard industry translations (e.g., TREO -> 总稀土氧化物, NdPr -> 钕镨, Nb2O5 -> 铌, Sc -> 钪).
    3. MULTI-COMMODITY EXTRACTION: If a table row contains multiple grades, create a SEPARATE JSON object for each commodity. Do not combine them.
    4. NUMERIC PURITY: 'reserve', 'grade', and 'average_price' must contain ONLY numbers. Move all symbols, units, and ranges out of these fields.
    5. DATA PRIORITY: Extract 'Ore Reserves' if available. If not, extract 'Mineral Resources'.
    6. PRICE SEARCH PROTOCOL: First search the document for 'Project Economics' or 'Pricing Assumptions'. If pricing values are not found in the text, use default benchmarks (NdPr: 115.00, Nb2O5: 55.00, Sc: 900.00).
    7. CLASSIFICATION & TOTALS DIFFERENTIATION:
       - 'Total': Use this ONLY for the single, absolute final aggregate total of the entire project deposit.
       - 'Sub Total': Use this if a row combines multiple categories together but is NOT the final global total (e.g., 'Total Measured & Indicated', or 'Total Reserves').
    8. SEQUENCE HIERARCHY & TIE-BREAKER:
       - Rank 0: The absolute final summary/aggregate total for the project. CRITICAL TIE-BREAKER: If multiple total options exist for the same project area (e.g., a larger low-grade total vs. a smaller high-grade total), you MUST assign Rank 0 to the entry with the HIGHER GRADE value.
       - Rank 1: Alternative or secondary total options that lost the tie-breaker due to a lower grade.
       - Rank 2: The highest-confidence individual category breakdown (e.g., Proved/Measured).
       - Rank 3+: Lower-confidence categories (e.g., Probable/Inferred).
    10. EXCLUSION: Ignore peer comparison data or competitor tables; extract ONLY data belonging to the company presenting.
    """

def get_financial_prompt():
    return """
    You are a corporate financial analyst. Extract high-level company operational and financial results.
    
    Return a JSON list containing ONE object representing the company's financial reporting period. 
    The object MUST follow this schema:
    {
      "company_name": "Full Name of Corporate Entity",
      "reporting_year": "Four-digit integer representing the financial year (e.g., 2026)",
      "reporting_half": "Integer value strictly restricted to the range [0, 1, 2]. Use 1 for 1H/First Half, 2 for 2H/Second Half, and 0 if the document is a Full Year / Annual report."
      "reporting_currency": "Three-letter currency code (e.g., AUD, USD)",
      "revenue": "Numeric value ONLY",
      "underlyingEBITDA": "Numeric value ONLY",
      "Underlying EBIT": "Numeric value ONLY",
      "Cash and bullion": "Numeric value ONLY",
      "current debt": "Numeric value ONLY",
      "debt due in 1 year": "Numeric value ONLY",
      "non_current_debt": "Numeric value ONLY",
      "net_cash_position": "Numeric value ONLY",
      "net_debt_to_ebitda": "Float value or null representing (Total Debt - Cash) / EBITDA",
      "interest_coverage_ratio": "Float value or null representing EBIT / Interest Expense"
    }
    
    CRITICAL DATA LAWS:
    1. CONVERT TO RAW ABSOLUTE VALUES: For all currency and financial values representing millions or billions (e.g., Revenue, EBITDA, Cash, Debt), you MUST convert them to their full raw values. For example, 883.0 million must be written as 883000000.0, and 3.414 billion must be written as 3414000000.0. Do not output abbreviated short decimals.
    2. NUMERIC PURITY: Financial metrics fields must contain ONLY raw numbers or floats. Move all symbols, letters (such as 'M' or 'B'), and currency markers out of these fields.
    3. DATA PRIORITY: Extract 'Underlying' figures for EBITDA and EBIT if present to strip out one-off statutory adjustments.
    4. ABSENCE HANDLING: If a specific field is completely missing or not applicable (e.g., if the company carries zero debt), return 0.0 or null for that field.
    """

async def extract_all_data_simultaneously(full_pdf_text, taskTypes=["resource", "financial"]):
    """
    Triggers both the mining asset analysis and corporate financial analysis 
    at the exact same time, returning a clean combined structure.
    """
    print("🚀 Spawning concurrent AI tasks for Resource and Financial structures...")
    
    # Run both tasks concurrently using asyncio.gather
    for current_type in taskTypes:
        match current_type:
            case "resource":
                return await call_specialized_extraction(full_pdf_text, "resource")
            case "financial":
                return await call_specialized_extraction(full_pdf_text, "financial")
            case _:     
                resource_task = call_specialized_extraction(full_pdf_text, "resource")
                financial_task = call_specialized_extraction(full_pdf_text, "financial")
                resource_results, financial_results = await asyncio.gather(resource_task, financial_task)
        
                # Package them together for immediate consumption or exporting to .jsonl files
                combined_payload = {
                    "resource_data": resource_results,
                    "financial_data": financial_results
                }
                
                print("✅ Dual-extraction completed successfully.")
                return combined_payload

async def call_specialized_extraction(full_pdf_text, task_type):
    """
    Asynchronous network worker.
    1. Grabs just the static instructions (no full_pdf_text inside them).
    2. Bundles instructions and text using a list in generate_content().
    3. Handles 429 rate limits safely without blocking other async tasks.
    """
    # 1. Fetch only the core instructions string based on the task type
    if task_type == "resource":
        instructions = get_resource_prompt()
    elif task_type == "financial":
        instructions = get_financial_prompt()
    else:
        raise ValueError(f"Invalid task_type: {task_type}")

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"},
    )

    # 2. Re-introduce your robust rate-limiting while loop
    wait_time = 30
    while True:
        try:
            loop = asyncio.get_running_loop()

            # Execute the synchronous API call in an executor thread.
            # Notice we pass instructions, labels, and text as a unified list.
            response = await loop.run_in_executor(
                None,
                lambda: model.generate_content(
                    [instructions, "\n\nText content to analyze:\n", full_pdf_text]
                ),
            )

            # Post-success safety throttle: non-blocking sleep for 4 seconds
            # to preserve your Free Tier RPM (Requests Per Minute) quota
            await asyncio.sleep(4)

            return json.loads(response.text)

        except ResourceExhausted as e:
            # Catches your 429 quota limits cleanly
            print(
                f"\n[429 Quota Exceeded on {task_type.upper()}]: Rate limit hit."
            )
            print(f"Retrying this task pipeline in {wait_time} seconds...")

            # CRITICAL FOR ASYNC: Use asyncio.sleep so other concurrent tasks
            # can keep processing while this specific task waits out its penalty box.
            await asyncio.sleep(wait_time)

            # Exponential backoff scaling
            wait_time *= 1.5
            continue

        except Exception as e:
            # Catches formatting, syntax, or critical network Drops
            print(f"Extraction Error on {task_type.upper()}: {e}")
            raise e