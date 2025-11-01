# Hotel & Weather ETL Pipeline on Azure Databricks (Terraform + Medallion Architecture)

## 📌 Overview
This project implements a complete **ETL pipeline** using **Azure Databricks** with **Medallion Architecture** (Bronze → Silver → Gold).  
Azure resources are provisioned automatically using **Terraform**, and the pipeline processes **Expedia (Avro)** and **Hotel Weather (Parquet)** datasets stored in **Azure Data Lake Storage Gen2**.  
The workflow orchestrates data ingestion, transformation, and analytics tasks via **Databricks Workflows**.

---

## 🚀 Steps Implemented

### **Step 0 — Provision Azure Resources using Terraform**
1. Configured `main.tf` with Azure subscription & resource group details.
2. Declared variables in `variables.tf` for:
   - Resource group name
   - Storage account name
   - Location
3. Ran Terraform workflow:
   ```bash
   terraform init
   terraform plan
   terraform apply

4. Resources created:
Azure Resource Group
Azure Storage Account (ADLS Gen2)
Azure Databricks Workspace
Containers for raw data

![alt text](image.png)
![alt text](image-1.png)
![alt text](image-2.png)
![alt text](image-3.png)
![alt text](image-4.png)

Step 1 — Create Metadata Schemas
Notebook: 01_create_metadata

Created schemas for bronze, silver, and gold layers in Azure Databricks.
Bronze stores raw encrypted data, Silver stores cleaned encrypted data, Gold stores decrypted analytical results.
python


spark.sql("CREATE DATABASE IF NOT EXISTS bronze")
spark.sql("CREATE DATABASE IF NOT EXISTS silver")
spark.sql("CREATE DATABASE IF NOT EXISTS gold")
![alt text](image-5.png)


Step 2 — Load Raw Data to Bronze
Notebook: 02_load_bronze_data

Configured ADLS access:
python


spark.conf.set("fs.azure.account.key.<storage-account>.blob.core.windows.net", "<access-key>")
Read Expedia dataset (Avro format).
Read Hotel Weather dataset (Partitioned Parquet).
Created utils/encryption_util notebook for AES/Fernet encryption & decryption.
Encrypted PII fields:
Expedia: user_id
Hotel Weather: address, name
Saved as:

bronze.expedia_raw  
bronze.hotel_weather_raw

![alt text](<Screenshot 2025-11-01 183210.png>)

Step 3 — Bronze → Silver
Notebook: 03_bronze_to_silver

Read bronze.expedia_raw & bronze.hotel_weather_raw.
Decrypt PII fields temporarily for processing.
Transformations:
Trim whitespace
Standardize dates (to_timestamp)
Cast columns to correct types
Replace blanks with NULL
Drop NULLs in critical fields
Remove duplicates
Re-encrypt PII.
Save as:

silver.expedia_processed  
silver.hotel_weather_processed

![alt text](<Screenshot 2025-11-01 190351.png>)


Step 4 — Silver → Gold Analytics
Notebook: 04_silver_to_gold

Read Silver tables & decrypt PII.

Joined by hotel_id and stay dates.

Calculated metrics:

1. Top 10 Hotels with Max Absolute Temperature Difference per Month
python


from pyspark.sql.functions import max as spark_max, min as spark_min, abs as spark_abs
Output → gold.top_10_temp_diff_monthly

2. Top 10 Most Visited Hotels per Month
python


from pyspark.sql.functions import count
Output → gold.top_10_busiest_hotels_monthly

3. Weather Trend for Extended Stays (> 7 days)
python


from pyspark.sql.functions import first, last, avg
Output → gold.weather_trend_extended_stay

![alt text](<Screenshot 2025-11-01 192602.png>)
![alt text](<Screenshot 2025-11-01 192612.png>)
![alt text](<Screenshot 2025-11-01 192624.png>)

Step 5 — Orchestration via Databricks Workflow
Created a workflow named hotel_weather_etl_pipeline.
Added tasks:


01_create_metadata → 02_load_bronze_data → 03_bronze_to_silver → 04_silver_to_gold
Configured dependency chain and failure notification to email.
Ran job → all tasks executed in sequence.

![alt text](<Screenshot 2025-11-01 195418.png>)
![alt text](<Screenshot 2025-11-01 194226.png>)
![alt text](<Screenshot 2025-11-01 195151.png>)
![alt text](<Screenshot 2025-11-01 195339.png>)
![alt text](<Screenshot 2025-11-01 195444.png>)
![alt text](<Screenshot 2025-11-01 195708.png>)
