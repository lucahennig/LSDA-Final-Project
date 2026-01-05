# LSDA Final Project Documentation

### Introduction

In an increasingly data-driven world, we are finding more and more examples of media made based on what has worked in the past rather than creative whim. Whether this is a greedy capitalist money-grab or the fair hand of the market, the fact is that more and more pieces of media are being created based on data. A clear example of this is Netflix's algorithms, which have led the tech giant to create films designed to please audiences and maximize company profit. With the business world heading in a more data-driven direction, I think its safe to say that it is only a matter of time untill these same optimization algorithms are formed and used on other media. This data pipeline aims at showing a possible way to apply optimization algortithms to books.

### Stakeholders & Value

For this project, I imagined the client as a mid-to-large size publishing company, who want to derive analytics both to improve their book sales, by selecting titles that fit "bestseller" characetristics, as well as to automatically reject titles whose information is far outside the possible bestseller specifications.

The stakeholders would be publishing management, who could recive quartery / monthly analytics for their own book's sales. Based on these analytics, large-scale shifts in publishing focus could be made, all with the low cost and time efficiency inherint to cloud computing.

### Pipeline Architecture

The pipeline architecture would flow as such:
- First, the batch data of new book sales is uploaded to the S3 folder "raw", indicating raw data
- Second, the raw data is enriched via a lambda function pulling information from the google books API. In this case the columns pulled are "page count" and "maturity rating" variables. The enriched data is uploaded to the "enriched" S3 bucket
- Third, any books with failed queries can be investigated, or, if there are few of them, can be removed from the data. The final data is uploaded to a "enriched-and-filtered" S3 bucket, completing the ETL process.
- Fourth, a crawler populates a table based on the "enriched-and-filtered" folder
- Fifth, the table can be queried by data scientists or the IT team via AWS athena, and monthly / quartery performance and trend reports and can be made

As a test case, a ~1000 row kaggle dataset was used containing book and sales information.

Original dataset:
- https://www.kaggle.com/datasets/thedevastator/books-sales-and-ratings

### Implementation

In practice, the above steps performed as such on the test dataset:
- Uploading had no issues
- A lambda function was created via python that enriched book data row by row. This function can be found in the repository as "enrich-book-data.py". The query ran into issues, as many foreign language titles had their name in their native language (eg. "Around the world in eighty days" was "Le tour du monde en quatre-vingts jours"), causing the API to return no results for the query. In a production implementation, it can be specified that all the data should be supplied in english.
- The filtering function worked well ("filter-book-data.py" in the repository), as all books with a failed query had a default page_count of -1. These were filtered out. The CSV had to be saved with a ";" delimiter, to ensure the crawler did not split "," seperated listed author names into seperate cells.
- The crawler was created and ran smoothly
- In Athena, the delimiter was specified as ";", and finally the data could be queried.

The whole process would take ~25 minutes (1m for uploading, 15m for lambda functions, 2m for crawler, and 7m for querying), and cost $0.2, a very cheap price for analytics, which is important to note as the value is more indirect than direct.

### Implementation - screenshots

- Final S3 folders:
![alt text](<Images/image-4.png>)

- Final Lambda view:
![alt text](<Images/image-5.png>)

- Crawler runs:
![alt text](<Images/image-6.png>)

- Final table column names and types:
![alt text](<Images/image-7.png>)

- Final data structure in AWS Athena:
![alt text](<Images/image-8.png>)

- The same query, showing the added data:
![alt text](<Images/image-9.png>)

### Sample Queries

Three sample queries were created, two analyzing sales, and one analyzing general trend of published books.

Query 1 analyzed average units sold groubed by the new "mature" and "not mature" categories
- SELECT maturity_rating, avg("units sold") FROM "AwsDataCatalog"."books"."table_enriched_and_filtered" group by maturity_rating order by maturity_rating desc

![alt text](<Images/image-1.png>)

This shows very little difference between the maturity ratings, so perhaps publishers shouldn't shy away from heavier content

Query 2 checked average book length over binned decades
- SELECT
    ("publishing year" / 10) * 10 AS decade,
    AVG(page_count) AS avg_page_count
FROM "AwsDataCatalog"."books"."table_enriched_and_filtered"
GROUP BY ("publishing year" / 10) * 10
ORDER BY decade desc

![alt text](<Images/image-2.png>)

This shows an upward trend in bestseller length till the 2000s, then a 50 page decrease between the 2000s and 2010s

Query 3 checks average publisher revenue & average page length (highly correlated with COGS) by genre
- SELECT genre, avg("publisher revenue") as "average publisher revenue", avg(page_count) as "average page count" from "AwsDataCatalog"."books"."table_enriched_and_filtered" group by genre order by genre desc

![alt text](<Images/image-3.png>)

As can be seen, fiction has both the highest average revenue and the lowest average page count, while genre-fiction and non-fiction are comparable, with non-fiction books being slightly longer. This seems to incentivize publishing fiction over other genres.
Note here than an additional category "children" was ommited as there were very few values in the dataset and gave skewed results.

### Supported KPIs

The following specific KPIs could be supported by the above architecture:
- Book application throughput time - by automatically rejecting books that have observation values badly correlated with publisher revenue
- Average revenue per book - by optimizing for titles that fit high-selling criteria
- COGS per unit - by selecting books with high performance values and lower page counts

These optimizations would bring better revenue to the firm at a - as seen before - extremely low price and time efficient cost, and demonstrate the power and usability of modern cloud computing.
