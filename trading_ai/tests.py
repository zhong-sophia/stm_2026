import os
import django
import json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stm.settings')
print("CWD:", os.getcwd())
django.setup()
# 🛡️ ALLOW DJANGO ORM TO RUN IN ASYNC ENVIRONMENT FOR SCRIPTS
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"

# ✅ Use full import path (cleaner)
from trading_ai.services.asxapi_service import *
from collections import defaultdict
import asyncio


# Create your tests here.
async def main():
    ticker = "HAS"
    market = "AX"

    print(f"Testing {ticker}...\n")
    ai_results_resource, ai_results_financial, cache_result_key_resource, cache_result_key_financial = await fetch_company_presentations(ticker)

    if not ai_results_resource and not ai_results_financial:
        print("No results found")
        return
    
    # 1. Retrieve the company object from the database using the ticker
    try:
        asxcompany = ASXCompany.objects.get(code=ticker, market=market)
    except ASXCompany.DoesNotExist:
        print(f"Error: Company with ticker {ticker} not found in database.")
        return
    # 1. Filter out entries where the project is "Unknown" (case-insensitive)
    # This handles the AI returning "Unknown", "unknown", or None
    clean_results = [
        #r for r in ai_results 
        r for r in ai_results_resource
        if r.get("project") and str(r.get("project")).lower() != "unknown"
    ]
    # 2. Group the AI results by project name first
    grouped_data = defaultdict(list)
    for r in clean_results:
        project_name = r.get("project", "Unknown")
        grouped_data[project_name].append(r)

    results_list = []

    # 3. Iterate through each project group
    for project_name, items in grouped_data.items():
        
        # Clear the database for THIS project and THIS ticker
        ASXCompany_resources.objects.filter(
            ASXCompany=asxcompany, 
            project_name=project_name
        ).delete()
        
        # 4. Save only the valid items
        for item in items:
            save_extracted_data(ticker, item)
            results_list.append(item)

    # print(f"\n--- Extracted Data for: {ticker} ---")
    # print(json.dumps(results_list, indent=4))
    save_airesults_tolocal(cache_result_key_resource, ticker, results_list)

    #save financial results to db
    results_list = []
    for item in ai_results_financial:
        save_extracted_financials(ticker, item)
        results_list.append(item)

    save_airesults_tolocal(f"{cache_result_key_financial}", ticker, results_list)

def save_airesults_tolocal(filename,ticker, results_list):
    TARGET_DIR = r"C:\temp\stm_ai_results"
    if not os.path.exists(TARGET_DIR):
        os.makedirs(TARGET_DIR)

    # 2. Clean the ticker/project name so it's a valid Windows filename
    # Removes characters like /, \, :, *, ?, ", <, >, |
    file_name = re.sub(r'[\\/*?:"<>| ]', '_', f"{filename}.jsonl")
    file_path = os.path.join(TARGET_DIR, file_name)

    # 3. Write the pretty-printed JSON directly to the file
    try:
        with open(file_path, "w", encoding="utf-8") as json_file:
            for item in results_list:
                json.dump(item, json_file)
                json_file.write("\n")
        
        print(f"Successfully saved extracted data to: {file_path}")

    except Exception as e:
        print(f"Failed to write data for {ticker} to disk: {e}")

if __name__ == "__main__":
    asyncio.run(main())


