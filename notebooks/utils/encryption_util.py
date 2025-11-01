# Databricks notebook source
from cryptography.fernet import Fernet
from pyspark.sql.functions import udf
from pyspark.sql.types import StringType

#  TEMP learning key — DO NOT hardcode in production
fernet_key = b'HlH7jmWZB_hTQnc0L_NWbHBS0ID0UvthzOGpNAQ5tZc='  # ← Replace with your generated key
fernet = Fernet(fernet_key)

def encrypt_value(val):
    if val is None:
        return None
    return fernet.encrypt(str(val).encode()).decode()

def decrypt_value(val):
    if val is None:
        return None
    return fernet.decrypt(val.encode()).decode()

encrypt_udf = udf(encrypt_value, StringType())
decrypt_udf = udf(decrypt_value, StringType())

def encrypt_df_columns(df, columns):
    for c in columns:
        df = df.withColumn(c, encrypt_udf(df[c]))
    return df

def decrypt_df_columns(df, columns):
    for c in columns:
        df = df.withColumn(c, decrypt_udf(df[c]))
    return df