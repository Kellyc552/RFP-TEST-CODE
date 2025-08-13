from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential
import os

AZURE_LANGUAGE_KEY = os.getenv("AZURE_LANGUAGE_KEY")
AZURE_LANGUAGE_ENDPOINT = os.getenv("AZURE_LANGUAGE_ENDPOINT")

credential = AzureKeyCredential(AZURE_LANGUAGE_KEY)
client = TextAnalyticsClient(endpoint=AZURE_LANGUAGE_ENDPOINT, credential=credential)

def extract_key_phrases(text):
    response = client.extract_key_phrases(documents=[text])[0]
    return response.key_phrases if not response.is_error else []

def extract_entities(text):
    response = client.recognize_entities(documents=[text])[0]
    return [(ent.text, ent.category) for ent in response.entities] if not response.is_error else []
