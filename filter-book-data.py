#libraries
import boto3
import csv
import io

def lambda_handler(event, context):
    #getting the csv
    s3 = boto3.client('s3')
    bucket_name = 'book-data-pipeline'
    source_key = 'enriched/enriched_data.csv'
    destination_key = 'enriched-and-filtered/enriched_data.csv'
    
    #getting the file
    response = s3.get_object(Bucket=bucket_name, Key=source_key)
    lines = response['Body'].read().decode('utf-8').splitlines()
    
    #processing it
    reader = csv.DictReader(lines)
    output_data = []
    
    #for each value, we make sure the page count is greater than 0. If the query failed the count would be -1
    for row in reader:
        try:
            if int(row['page_count']) > 0:
                output_data.append(row)
        except (ValueError, KeyError):
            continue
            
    output_buffer = io.StringIO()
    if output_data:
        writer = csv.DictWriter(output_buffer, fieldnames=reader.fieldnames, delimiter=';')
        writer.writeheader()
        writer.writerows(output_data)
        
        #upload to S3
        s3.put_object(
            Bucket=bucket_name,
            Key=destination_key,
            Body=output_buffer.getvalue()
        )
        
    return {'statusCode': 200, 'body': 'Filtered successfully using standard library'}