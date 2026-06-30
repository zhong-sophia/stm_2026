import asyncio
from unicodedata import name

from django.core.cache import cache
import sys

import requests
from datetime import date, datetime, timedelta
import re
from pathlib import Path
import pdfplumber
import json               
from shares.models import ASXCompany, ASXCompany_financials, ASXCompany_resources, ResourceList
#from pypdf import PdfReader
from trading_ai.services.gemini_ai import extract_all_data_simultaneously, extract_data_with_ai

def get_ticker_info(ticker):
    #first get entity id for the ticker, then get announcements for that entity id, then filter for presentations and quarterly reports, then download the pdfs and return the urls.
    url = "https://asx.api.markitdigital.com/asx-research/1.0/search/predictive"
    params = {
        "searchText": ticker,
    }

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
    }

    result = requests.get(url, headers=headers, params=params, timeout=10)
    result.raise_for_status()

    data = result.json()
    items = data.get("data", {}).get("items", [])

    return items[0] if items else None

def get_announcements(entityXid):
    #first get entity id for the ticker, then get announcements for that entity id, set 25 will get up to 3 years of reports, including presentation etc
    url = "https://asx.api.markitdigital.com/asx-research/1.0/markets/announcements"

    params = {
        "entityXids": entityXid,
        "page": 0,
        "itemsPerPage": 25,
        "summaryCountsDate": date.today().isoformat(), #yyyy-mm-dd
        "includeFacets": "true",
        "announcementTypes": '["periodic reports"]', #including presentation,
    }

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
    }

    result = requests.get(url, headers=headers, params=params, timeout=10)
    result.raise_for_status()
    data = result.json()
    items = data.get("data", {}).get("items", [])

    # sort the announcements by date, latest first
    # uses a fallback empty string "" if a specific announcement is missing the date key
    items.sort(key = lambda x: x.get("date",""), reverse=True)
    return items

# only return the latest item for each type, e.g., presentation, year presentation, report etc.
def pick_best_announcement(items, pickUpTypes=["presentations", "yearPresentations", "reports"]):
    presentations = []
    yearPresentations = []
    reports = []

    for item in items:
        types_lower = [t.lower() for t in item.get("announcementTypes", [])]
        headline_lower = item.get("headline", "").lower()

        if "company presentation" in types_lower:
            if "year" in headline_lower or "annual" in headline_lower:
                yearPresentations.append(item)
                break  # prioritize year presentations if available
            else:
                if len(presentations) < 3: 
                    presentations.append(item) #always prefer to get presentation if available
                else:
                    break  # stop after finding 3 presentations

        elif any(t in types_lower for t in [
            "annual report",
            "half year accounts",
            "half yearly report",
            "preliminary final report"
        ]):
            if len(reports) < 3:  # limit to 3 reports
                reports.append(item)
            else:
                continue

    def latest(lst):
        return sorted(lst, key=lambda x: x["date"], reverse=True)[0]

    # run priority switch
    # python automatically creates and defines current_type here
    for current_type in pickUpTypes:
        match current_type:
            case "presentations" if presentations:
                return latest(presentations) 
            case "yearPresentations" if yearPresentations:
                return latest(yearPresentations)
            case "reports" if reports:
                return latest(reports) 
    
    #global fallback if your preferred loop types didn't find a match
    if yearPresentations:
        return latest(yearPresentations)
    elif presentations:
        return latest(presentations)
    elif reports:
        return latest(reports)
    else:
        return None

def download_pdf(item):
    documentKey = item["documentKey"]
    #https://cdn-api.markitdigital.com/apiman-gateway/ASX/asx-research/1.0/file/2924-02925107-6A1255757&v=undefined
    url = f"https://cdn-api.markitdigital.com/apiman-gateway/ASX/asx-research/1.0/file/{documentKey}&v=undefined"

    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    symbol = item["symbol"]
    headline = clean_filename(item["headline"])

    filename = f"{symbol}_{headline}_{item['date'][:10]}.pdf"
    BASE_DIR = Path(__file__).resolve().parent.parent 
    DOWNLOAD_DIR = BASE_DIR / "downloads"
    DOWNLOAD_DIR.mkdir(exist_ok=True)
    filepath = DOWNLOAD_DIR/filename 
    # cache_key =  filename
    # pdf_text = cache.get(cache_key)
    # #check cache first
    # if pdf_text:
    #     return pdf_text
    
    #check if file already exists
    if not filepath.exists():
        result = requests.get(url, headers=headers)
        result.raise_for_status()
        filepath.write_bytes(result.content)  # Save PDF to disk

    return str(filepath)
    # pdf_text = extract_pdf_text(filepath)
    # cache.set(cache_key, pdf_text, timeout=60*60*24)  # cache for 24 hours

    # return pdf_text

# def extract_pdf_text(filepath):
#     reader = PdfReader(filepath)
#     text = ""

#     for page in reader.pages:
#         text += page.extract_text() or ""

#     return text

def clean_filename(text):
    # remove invalid filename characters
    text = re.sub(r'[\\/*?:"<>|]', "", text)
    # replace spaces with underscore
    text = text.replace(" ", "_")
    return text

async def fetch_company_presentations(ticker):
    info = get_ticker_info(ticker)
    entityXid = info.get("xidEntity") if info else None
    if not entityXid:
        print(f"No entityXid found for ticker {ticker}")
        return []
    data = get_announcements(entityXid)
    resource_item = pick_best_announcement(data,pickUpTypes=["presentations"])
    financial_item = pick_best_announcement(data,pickUpTypes=["yearPresentations"])

    items_to_process = [
        ("resource", resource_item),
        ("financial", financial_item)
    ]
    
    cache.delete('AUZ_Investor_Update_Presentation_2026-04-21_ai') #delete AUZ cache key
    cache.delete('HAS_Corporate_Presentation_May_2026_2026-05-12_ai') #delete HAS cache key

    pipeline_outputs = {
        "resource": {"data": None, "cache_key": None},
        "financial": {"data": None, "cache_key": None}
    }

    for item_type, item in items_to_process:  # limit (important!)
        if not item:
            continue
        filePath = download_pdf(item)
        cachePath = filePath.replace(".pdf", ".json")
        if not Path(cachePath).exists():
            cache_pdf_content(filePath, cachePath)
        data_from_json = load_cached_pdf(cachePath)

        file_stem = Path(filePath).stem
        cache_result_key = f"{file_stem}_{item_type}_ai"  #without extensions
        cached_result = cache.get(cache_result_key)
        if cached_result:
            pipeline_outputs[item_type]["data"] = cached_result
            pipeline_outputs[item_type]["cache_key"]= cache_result_key
        else:
            full_report_text = " ".join([page.get("text", "") for page in data_from_json])
            #ai_data = extract_data_with_ai(full_report_text, taskTypes=[item_type])
            ai_data = await extract_all_data_simultaneously(full_report_text,taskTypes=[item_type])
            cache.set(cache_result_key, ai_data, timeout=60*60*24*7)  # cache for 7 days
            pipeline_outputs[item_type]["data"] = ai_data
            pipeline_outputs[item_type]["cache_key"]= cache_result_key

    return (
        pipeline_outputs["resource"]["data"],
        pipeline_outputs["financial"]["data"],
        pipeline_outputs["resource"]["cache_key"],
        pipeline_outputs["financial"]["cache_key"]
    )        

def clean_text(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)  # replace multiple whitespace with single space
    return text

def cache_pdf_content(pdf_path, cache_path):
    data = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            # Save text and table data separately for high-fidelity caching
            data.append({
                "page": i + 1,
                "text": page.extract_text(),
                "tables": page.extract_tables()
            })
    
    #convert .pdf to .json and save to disk
    with open(cache_path, 'w') as f:
        json.dump(data, f)

def load_cached_pdf(cache_path):
    with open(cache_path, 'r', encoding='utf-8') as f:
        return json.load(f)
# def find_cashflow(text):
#     patterns=[
#         r"cash and cash equivalents[^0-9]{0,20}(\$?\s?\d+\.?\d*\s?(million|billion)?)",
#         r"cash on hand[^0-9]{0,20}(\$?\s?\d+\.?\d*\s?(million|billion)?)",
#     ]
#     return [re.search(p, text) for p in patterns]

# def find_liabilities(text):
#     patterns=[
#         r"net debt[^0-9]{0,20}(\$?\s?\d+\.?\d*\s?(million|billion)?)",
#         r"total liabilities[^0-9]{0,20}(\$?\s?\d+\.?\d*\s?(million|billion)?)",
#         r"borrowings[^0-9]{0,20}(\$?\s?\d+\.?\d*\s?(million|billion)?)",
#     ]
#     return [re.search(p, text) for p in patterns]

# def find_reserves(text):
#     patterns =[
#         r"measured and indicated.*?(\d+\.?\d*\s?(mt|moz|t))",
#         r"proven and probable.*?(\d+\.?\d*\s?(mt|moz|t))",
#         r"mineral resources.*?(\d+\.?\d*\s?(mt|moz|t))",
#     ]
#     return [re.search(p, text) for p in patterns]

# def extract_text(filepath):
#     text = ""
#     with pdfplumber.open(filepath) as pdf:
#         for page in pdf.pages:
#             text += page.extract_text() or ""
#     return text

# def extract_financials_from_pdf(filepath):
#     text = clean_text(extract_text(filepath))

#     return {
#         "cashflow": find_cashflow(text),
#         "liabilities": find_liabilities(text),
#         "reserves": find_reserves(text),
#     }
def get_resourceType_list():
    resource_types = list(ResourceList.objects.exclude(priority=0).values("resource_type", "resource_symbol").distinct())
    return resource_types

def resource_patterns():
    extraction_patterns = {
        # Captures: "6.3 Mt", "28 Mt", "Resource of 50t", allow handle "core of 6.3mt"
        # Added: Support for ':' and handles 'core/inventory' keywords seen in image_f3bbb2.jpg
        "reserve": r'(?:reserve|resource|inventory|core)\s+(?:of\s+)?([\d\.]+\s*(?:mt|tonnes|t|moz|koz))',

        # Captures: "Flemington —", "Sunrise Project", "Burra"
        # Improved: Captures title-case names followed by common mining suffixes
        "project": r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*(?:Project|Mine|Deposit|Asset|—)',

        # Captures: "New South Wales", "Australia", "located in Canada"
        "country": r'(?:located in|country:|position in|in)\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',

        # Captures: "@ 446 ppm", "grade: 1.2%", "at ~217 ppm"
        # Added: The '@' symbol and '~' (approximate) symbol support
        "grade": r'(?:grade|content|@|at)\s*(?:of|is|~)?\s*([\d\.]+\s*(?:%|ppm|g/t|opt))'
    }
    return extraction_patterns

def save_extracted_data(ticker, item):
    asxcompany = ASXCompany.objects.filter(code=ticker).first()
    if not asxcompany:
        print(f"No ASXCompany found for ticker {ticker}")
        return
    
    resource = item.get("resource", "Unknown")
    # Get the value safely as a string
    raw_reserve = item.get("reserve", "Unknown")
    TARGET_CLASSIFICATION = "Total"
    classification = item.get("classification")

    # RULE 1: Only save the 'Total' rows to keep the DB clean
    if TARGET_CLASSIFICATION not in classification:
        print(f"Skipping non-Total classification for {ticker} in project {item.get('project', 'Unknown')}. Found classification: {classification}")
        return
    # Clean it: Ensure it's a string and strip whitespace
    # This prevents the tuple ('28 Mt',) issue
    clean_reserve = str(raw_reserve).strip()

    if resource == "Unknown":
        print(f"unknown resource for {ticker} in project {item.get('project', 'Unknown')}. Skipping entry.")
        return

    project_name = item.get("project", "Unknown")
    if (project_name == "Unknown"):
        print(f"unknown project for {ticker} with resource {resource}. Skipping entry.")
        return
    # 1. Get or Create the master ResourceList entry (e.g., Scandium)
    # This ensures the commodity exists in your global list
    resource_master, created = ResourceList.objects.update_or_create(
        resource_type=resource,
        defaults={
            "resource_fullname": item.get("resource_name"),
            "average_price": item.get("average_price"),
            "price_unit": item.get("price_unit"),
            "chinese_name": item.get("chinese_name"),
            "usage": item.get("usage"),
            "priority": 1
        }
    )

    # 2. Check if THIS company already has THIS specific project/resource combination
    # This prevents duplicates in the ASXCompany_resources table
    obj, created = ASXCompany_resources.objects.update_or_create(
        ASXCompany=asxcompany,
        resource_type=resource_master,
        project_name=item.get("project", "Unknown"),
        location=item.get("location", "Unknown"),
        classification=classification, # Now this acts as a unique lookup
        sequence=item.get("sequence"),
        defaults={
            "reserve": clean_reserve,
            "grade": item.get("grade", "Unknown"),
            "reserve_unit": item.get("reserve_unit", "Unknown"),
            "grade_unit": item.get("grade_unit", "Unknown"),
            "country": item.get("country", "Unknown"),
            "state": item.get("state", "Unknown"),
        }
    )
    print(f"saved for {ticker} with resource {resource}.")

def save_extracted_financials(ticker, financial_item):
    if not financial_item:
        print(f"No financial data found for ticker {ticker}")
        return
    asxcompany = ASXCompany.objects.filter(code=ticker).first()
    if not asxcompany:
        print(f"No ASXCompany found for ticker {ticker}")
        return
    
    obj, created = ASXCompany_financials.objects.update_or_create(
        ASXCompany=asxcompany,
        reporting_year=financial_item.get("reporting_year"),
        reporting_half=financial_item.get("reporting_half"),
        defaults={
            "reporting_currency": financial_item.get("reporting_currency", "Unknown"),
            "revenue": financial_item.get("revenue"),
            "ebitda": financial_item.get("underlyingEBITDA"),
            "ebit": financial_item.get("Underlying EBIT"),
            "cash": financial_item.get("Cash and bullion"),
            "current_debt": financial_item.get("current debt"),
            "debt_due_within_12Mth": financial_item.get("debt due in 1 year"),
            "non_current_debt": financial_item.get("non_current_debt"),
            "net_cash_position": financial_item.get("net_cash_position"),
            "net_debt_to_ebitda": financial_item.get("net_debt_to_ebitda"),
            "interest_coverage_ratio": financial_item.get("interest_coverage_ratio"),
        }
    )
# In asxapi_service.py

# def extract_company_centric_resources(pdf_text):
#     # --- 1. DYNAMIC ANCHORING (Identify the First Mentioned Project) ---
#     # We find all "X Project" mentions and assume the first one is the "Owner"
#     all_project_mentions = list(re.finditer(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+Project', pdf_text))
    
#     if not all_project_mentions:
#         return []

#     # The first project mentioned in the doc is our Anchor (e.g., Flemington)
#     primary_project = all_project_mentions[0].group(1)
#     primary_project_pos = all_project_mentions[0].start()

#     # Dynamic Location: Search near the first project mention for geographic keywords
#     primary_location = "Unknown"
#     loc_context = pdf_text[max(0, primary_project_pos - 100) : primary_project_pos + 500]
#     loc_match = re.search(r'(?:Situated in|Location|State|Country|Region):\s*([A-Z][a-z]+(?:\s*,?\s*[A-Z][a-z]+)*)', loc_context, re.I)
#     if loc_match:
#         primary_location = loc_match.group(1).strip()

#     # --- 2. MAP ALL PROJECT LOCATIONS ---
#     # Store coordinates of every project mentioned (Anchor and Competitors)
#     project_map = [{"name": m.group(1), "pos": m.start()} for m in all_project_mentions]

#     summaries = []

#     # --- 3. RESOURCE EXTRACTION WITH PROXIMITY VALIDATION ---
#     resource_data_list = get_resourceType_list()  # Get resource types and symbols from DB
#     for item in resource_data_list:
#         target = re.escape(item['resource_symbol'] if item['resource_symbol'] else item['resource_type'])
        
#         # Matches Keywords (Resource/Inventory) -> Quantity (6.3mt) -> Symbol (Sc)
#         pattern = rf'(core|inventory|reserve|resource|deposit)\s+(?:of\s+)?([\d\.]+\s*(?:mt|tonnes|t|moz|koz)).*?\b{target}\b'
        
#         for match in re.finditer(pattern, pdf_text, re.IGNORECASE | re.MULTILINE):
#             match_pos = match.start()
            
#             # Find the "Mathematical Owner": Which project name is physically closest to this number?
#             # This handles the comparison on Page 6 where Syerston is closer to its own stats than Flemington is.
#             closest_project = min(project_map, key=lambda x: abs(x['pos'] - match_pos))

#             # VALIDATION RULE:
#             # We only accept the resource if the closest project name matches our Anchor[cite: 1]
#             if primary_project.lower() in closest_project['name'].lower():
#                 summary = {
#                     "resource": item['resource_type'],
#                     "found_as": f"{item.get('resource_symbol', '')} ({item['resource_type']})",
#                     "reserve": match.group(2).strip(), # e.g., "6.3mt"[cite: 1]
#                     "grade": "Not found",
#                     "project": primary_project,
#                     "location": primary_location
#                 }
                
#                 # Grade extraction (e.g., 446ppm)[cite: 1]
#                 grade_match = re.search(r'([\d\.]+\s*(?:ppm|ppb|%|g/t))', match.group(0), re.IGNORECASE)
#                 if grade_match:
#                     summary["grade"] = grade_match.group(1)

#                 summaries.append(summary)

#     return summaries

def extract_proximity_data_ver1(data_from_json, primary_project_name):
    extracted_items = []
    location_match = None
    
    for page_data in data_from_json:
        text = page_data.get("text", "")
        if not text:
            continue

        # 1. Find the Location (Looking for 'located/situated' near the project name)
        # Standard logic: find context window around project name
        # Improved generic pattern, if found location, then no need to search again
        if not location_match:
            location_pattern = fr"(?:{primary_project_name})?[\s\S]*?Location\s+(?:in|at)?\s*(?:the\s+)?([A-Z][\w\s,]+(?:District|Region|State|Territory|Province|Area|Country))"

            text = " ".join(text.split())  # Normalize whitespace for better regex matching
            location_match = re.search(location_pattern, text, re.IGNORECASE)
            primary_location = location_match.group(1) if location_match else "Not found"

        # 2. Find Resource Candidates (e.g., 6.3 Mt or 28 Mt)
        # Pattern: matches a number followed by Mt (Million tonnes)
        # Expanded list of units found in mining/commodity reports
        units = r"(?:Mt|mt|Moz|moz|kt|t|kg|oz|bbl|mmcf|boe|%|ppm|g/t)"
        # Matches: 6.3 Mt, 446 ppm, 1.3% etc.
        resource_pattern = fr"(\d+(?:\.\d+)?)\s*({units})"
        
        for match in re.finditer(resource_pattern, text):
            start_idx = match.start()
            # Define a 'context window' (150 chars before/after the number)
            context_window = text[max(0, start_idx - 150) : min(len(text), start_idx + 150)]
            # 2. Normalize Context (The "Pythonic Normalize" - equivalent to JS behavior)
            # This removes \n, \r, \t and multiple spaces in one go, don't lowercase for searching symbols
            normalized_context = " ".join(context_window.split())
            
            # 3. The "Peer Filter" logic
            # If a competitor project (like 'Syerston') is closer to the number than 'Flemington', ignore it
            if primary_project_name.lower() in normalized_context.lower():
                # --- NEW: Identify WHICH resource from the list ---
                found_res_name = "Unknown Resource"
                min_distance = float('inf')

                for res in get_resourceType_list():
                    res_type = res.get("resource_type", "").lower()
                    symbol = res.get("resource_symbol", "") 
                    # Use a Lookahead (?!\$|\d) to ensure 'C' is not followed by a '$' or a number
                    # This prevents matching C$ (Canadian Dollars) or A$ (Australian Dollars)
                    symbol_pattern = fr"\b{re.escape(symbol)}(?!\$|\d)\b"
                    name_pattern = fr"\b{re.escape(res_type)}\b"

                    # Combine them
                    pattern = fr"({name_pattern}|{symbol_pattern})"

                    for res_match in re.finditer(pattern, normalized_context, re.IGNORECASE if not symbol else 0):
                        
                        # Calculate distance from the center of the window (our number)
                        # normalized_context is ~300 chars, the number is at index ~150
                        distance = abs(150 - res_match.start())
                        
                        if distance < min_distance:
                            min_distance = distance
                            found_res_name = res.get("resource_type")
                # Extract the Grade near this specific resource
                # Expanded units for Grade/Quality
                # %: Base metals (Iron, Copper, Lithium)
                # g/t: Precious metals (Gold)
                # ppm: Critical metals (Scandium, Cobalt)
                # cpht: Diamonds/Gems
                # kcal/kg: Coal energy value
                grade_units = r"(?:%|ppm|g/t|opt|cpht|kcal/kg)"
                grade_match = re.search(fr"(\d+(?:\.\d+)?)\s*{grade_units}", normalized_context)
                grade = grade_match.group(0) if grade_match else "Not found"
                country, state = identify_country_and_state(primary_location)
                new_entry={
                    "project": primary_project_name,
                    "resource": found_res_name,
                    "location": primary_location,
                    "reserve": match.group(0),
                    "grade": grade,
                    "country": country,
                    "state": state
                }
                is_duplicate = any(
                    item["project"] == new_entry["project"]  and
                    item["resource"] == new_entry["resource"] and
                    item["location"] == new_entry["location"] 
                    for item in extracted_items
                )
                if not is_duplicate and found_res_name != "Unknown Resource":
                    extracted_items.append(new_entry)
                    
    return extracted_items


def identify_primary_project(cached_data):
    # Scan the first 3 pages (where the cover and summary are)
    for page in cached_data[:3]:
        text = page['text']
        if not text:
            continue
            
        # Regex to find "Name Project" or "Name Scandium Project"
        # It looks for words starting with a Capital letter followed by "Project"
        match = re.search(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+Project', text)
        
        if match:
            # Returns "Flemington" from "Flemington Scandium Project"
            # 1. Get the Anchor (The unique identifier)
            project_anchor = match.group(1).strip().split()[0].lower() 

            return project_anchor
            
    return "Unknown Project"

def identify_all_project_anchors(cached_data):
    anchors = set()
    
    # 1. Exclusion phrases for competitors/comparison (as discussed before)
    exclusion_patterns = [
        r"\bowns?\b", r"\bowned by\b", r"\bcontiguous to\b", 
        r"\badjacent to\b", r"\bsystem as\b", r"\bsimilar to\b", 
        r"\bproximity to\b", r"\bnear\b", r"[A-Z]{2,}'s\s+"
    ]
    combined_exclusion_regex = re.compile("|".join(exclusion_patterns), re.IGNORECASE)

    # 2. Words that are DESCRIPTORS, not NAMES
    # If the match consists ONLY of these words, it's not a unique project name.
    descriptors = {
        "high", "grade", "world", "class", "quality", "primary", "flagship", "advanced","investment","decade","stage","residual",
        "scandium", "cobalt", "nickel", "gold", "copper", "rare", "earths", "lithium",
        "iron", "ore", "niobium", "base", "metals", "critical", "mineral", "exploration"
    }

    for page in cached_data[:10]:
        text = " ".join(page.get('text', '').split())

        # Match "Title Case Word(s) + Project"
        pattern = r"([A-Z][\w]+(?:\s+[A-Z][\w]+)*)\s+Project"
        
        for match in re.finditer(pattern, text):
            full_match_start = match.start()
            project_name_raw = match.group(1).strip()
            
            # --- STEP 1: Exclusion Buffer Check (Competitors) ---
            context_before = text[max(0, full_match_start - 40) : full_match_start]
            if combined_exclusion_regex.search(context_before):
                continue

            # --- STEP 2: Descriptive Filter ---
            # Split the found name (e.g., "High Grade Scandium") into individual words
            name_parts = project_name_raw.lower().split()
            
            # Filter out the descriptive words to find the "True Name"
            # e.g., "High Grade Flemington Scandium" -> ["flemington"]
            true_name_parts = [word for word in name_parts if word not in descriptors]

            if not true_name_parts:
                # It was just "High-Grade Scandium Project" - no unique name found
                continue

            # The first word that ISN'T a descriptor is our Anchor
            anchor = true_name_parts[0]
            
            if len(anchor) > 2:
                anchors.add(anchor)
                
    return list(anchors)

# def identify_country_and_state(location_text):
#     # 1. Australian State Triggers (Abbreviations & Full Names)
#     # Using \b to ensure "WA" doesn't match "Washing"
#     au_map = {
#         "NSW": "New South Wales",
#         "QLD": "Queensland",
#         "WA": "Western Australia",
#         "VIC": "Victoria",
#         "TAS": "Tasmania",
#         "SA": "South Australia",
#         "NT": "Northern Territory",
#         "ACT": "Australian Capital Territory"
#     }

#     # Normalize whitespace first (removes \n and \t)
#     clean_text = " ".join(location_text.split())

#     # Check for Australian States first
#     for abbr, full_name in au_map.items():
#         # Match either the abbreviation or the full name as a whole word
#         pattern = fr"\b({re.escape(abbr)}|{re.escape(full_name)})\b"
#         if re.search(pattern, clean_text, re.IGNORECASE):
#             return "Australia", full_name

#     # 2. International Fallback (Add as needed)
#     international_regions = {
#         "Canada": ["Ontario", "Quebec", "BC"],
#         "USA": ["Nevada", "Arizona", "Texas"],
#         "Chile": ["Atacama", "Antofagasta"]
#     }

#     for country, regions in international_regions.items():
#         for region in regions:
#             if re.search(fr"\b{re.escape(region)}\b", clean_text, re.IGNORECASE):
#                 return country, region

#     return "International", "Not found"
def identify_country_and_state(location_text):
    """Identifies Australian State and Country using word boundaries."""
    au_map = {
        "NSW": "New South Wales", "QLD": "Queensland", "WA": "Western Australia",
        "VIC": "Victoria", "TAS": "Tasmania", "SA": "South Australia",
        "NT": "Northern Territory", "ACT": "Australian Capital Territory"
    }
    
    clean_text = " ".join(location_text.split())
    
    # 1. Check for Australia
    for abbr, full_name in au_map.items():
        pattern = fr"\b({re.escape(abbr)}|{re.escape(full_name)})\b"
        if re.search(pattern, clean_text, re.IGNORECASE):
            return "Australia", full_name

    # 2. International Fallback
    international_regions = {
        "Canada": ["Ontario", "Quebec", "BC"],
        "USA": ["Nevada", "Arizona", "Texas"],
        "Chile": ["Atacama", "Antofagasta"]
    }
    for country, regions in international_regions.items():
        for region in regions:
            if re.search(fr"\b{re.escape(region)}\b", clean_text, re.IGNORECASE):
                return country, region

    return "International", "Not found"

def extract_proximity_data(data_from_json, primary_project_name, resource_list):
    """
    Extracts mining data using a Peer Filter. 
    It ensures the primary_project is the closest name to the discovered value.
    """
    extracted_items = []
    
    # Create the anchor (first word, lowercased) to identify the project reliably
    project_anchor = primary_project_name.split()[0].strip().lower()

    for page_data in data_from_json:
        text = page_data.get("text", "")
        if not text:
            continue

        # Standardize whitespace for the entire page
        clean_page_text = " ".join(text.split())

        # Define unit patterns (Tonnage and Grade)
        units = r"(?:Mt|mt|Moz|moz|kt|t|kg|oz|bbl|mmcf|boe|%|ppm|g/t)"
        resource_pattern = fr"(\d+(?:\.\d+)?)\s*({units})"
        
        # Iterate through every 'value + unit' found on the page
        for match in re.finditer(resource_pattern, clean_page_text):
            start_idx = match.start()
            
            # Create a context window of 300 chars (150 before/after the number)
            context_start = max(0, start_idx - 150)
            context_end = min(len(clean_page_text), start_idx + 150)
            normalized_context = clean_page_text[context_start:context_end]
            
            # --- 1. PEER FILTER: Find the closest Project Name ---
            # We look for Capitalized words that might be project names
            projects_in_window = []
            for p_match in re.finditer(r'\b([A-Z][a-z]+)\b', normalized_context):
                name = p_match.group(1).lower()
                # Distance from the center of the window (where our number is)
                dist = abs(p_match.start() - 150)
                projects_in_window.append({"name": name, "dist": dist})

            if not projects_in_window:
                continue

            # Identify which project name is physically closest to the number
            closest_project = min(projects_in_window, key=lambda x: x['dist'])

            # ONLY proceed if the closest name matches our project's anchor
            if closest_project['name'] == project_anchor:
                
                # --- 2. IDENTIFY RESOURCE TYPE ---
                found_res_name = "Unknown Resource"
                min_res_dist = float('inf')
                
                for res in resource_list:
                    res_type = res.get("resource_type", "").lower()
                    symbol = res.get("resource_symbol", "")
                    
                    # Regex for exact word match (Symbol is case sensitive, Type is not)
                    res_pat = fr"\b({re.escape(res_type)}|{re.escape(symbol)})\b"
                    # If it's a short symbol like 'Sc', we don't use IGNORECASE to avoid 'scale'
                    flags = 0 if (symbol and len(symbol) <= 2) else re.IGNORECASE
                    
                    for r_match in re.finditer(res_pat, normalized_context, flags):
                        r_dist = abs(r_match.start() - 150)
                        if r_dist < min_res_dist:
                            min_res_dist = r_dist
                            found_res_name = res.get("resource_type")

                # --- 3. EXTRACT GRADE ---
                grade_units = r"(?:%|ppm|g/t|opt|cpht|kcal/kg)"
                grade_match = re.search(fr"(\d+(?:\.\d+)?)\s*{grade_units}", normalized_context)
                
                # --- 4. IDENTIFY GEOGRAPHY ---
                country, state = identify_country_and_state(normalized_context)

                # --- 5. PACKAGE DATA ---
                new_entry = {
                    "project": primary_project_name.replace('\n', ' ').strip(),
                    "resource": found_res_name,
                    "location": state if state != "Not found" else "General",
                    "reserve": match.group(0),
                    "grade": grade_match.group(0) if grade_match else "Not found",
                    "country": country,
                    "state": state
                }

                # --- 6. UNIQUENESS CHECK ---
                # Only add if the Project + Resource + Reserve combination is new
                if not any(all(item[k] == new_entry[k] for k in ("project", "resource", "reserve")) 
                           for item in extracted_items):
                    extracted_items.append(new_entry)
    return extracted_items
