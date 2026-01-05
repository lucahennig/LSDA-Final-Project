#libraries
import json
import csv
import boto3
import io
import os
from urllib.request import urlopen
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
import time
from urllib.error import HTTPError

#getting s3 buckets
s3_client = boto3.client('s3')

#function to enrich books
def fetch_book_details(row):
    #get title and author
    title = row.get('Book Name', '').strip()
    author = row.get('Author', '').strip()
    
    #default values, of course -1 would be impossible
    row['page_count'] = -1
    row['maturity_rating'] = 'UNKNOWN'
    
    #if theres no title return rows
    if not title:
        return row

    #query construction
    search_parts = [f'intitle:{title}']
    
    if author:
        search_parts.append(f'inauthor:{author}')
            
    search_query = " ".join(search_parts)
    encoded_query = quote(search_query)
    
    #query
    api_url = f"https://www.googleapis.com/books/v1/volumes?q={encoded_query}&maxResults=1&printType=books"

    req = Request(api_url)
    req.add_header('User-Agent', 'Mozilla/5.0')

    #queries the data, with retries in case too many requests are submitted
    max_retries = 3
    for attempt in range(max_retries):
        try:
            with urlopen(req, timeout=20) as res:
                print(f"connected, {encoded_query}")
                data = json.loads(res.read().decode())
                items = data.get('items', [])
                if items:
                    volume_info = items[0].get('volumeInfo', {})
                    row['page_count'] = volume_info.get('pageCount', 'couldnt find page count')
                    row['maturity_rating'] = volume_info.get('maturityRating', 'NOT_MATURE')
        except HTTPError as e:
            if e.code == 429: #too many requests
                wait_time = (2 ** attempt)
                print(f"Rate limited for {title}. Waiting {wait_time}s...")
                time.sleep(wait_time)
                continue
            else:
                print(f"HTTP Error {e.code} for {title}")
                break
        except Exception as e:
            print(f"General Error for {title}: {e}")
            break
        
    return row

#lambda function
def lambda_handler(event, context):

    #getting buckets
    bucket_name = 'book-data-pipeline'
    raw_prefix = 'raw/'
    enriched_prefix = 'enriched/'

    response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=raw_prefix)
    
    #error handling
    if 'Contents' not in response:
        return {"status": "error", "message": "No files found in raw/"}

    files_only = [f for f in response['Contents'] if f['Key'] != raw_prefix]
    if not files_only:
        return {"status": "error", "message": "Raw folder is empty"}
        
    latest_file = max(files_only, key=lambda x: x['LastModified'])
    source_key = latest_file['Key']

    #reading the csv
    obj = s3_client.get_object(Bucket=bucket_name, Key=source_key)
    lines = obj['Body'].read().decode('utf-8').splitlines()
    rows = list(csv.DictReader(lines))
    
    #getting enriched data, 6 rows at a time
    with ThreadPoolExecutor(max_workers=6) as executor:
        enriched_data = list(executor.map(fetch_book_details, rows))

    #more error handling
    if not enriched_data:
        return {"status": "error", "message": "No data to process"}

    #saving the new file
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=enriched_data[0].keys())
    writer.writeheader()
    writer.writerows(enriched_data)

    file_name = source_key.split('/')[-1]
    target_key = f"{enriched_prefix}enriched_data.csv"
    
    s3_client.put_object(
        Bucket=bucket_name, 
        Key=target_key, 
        Body=output.getvalue()
    )

    return {"status": "success", "processed": source_key, "target": target_key}