import openai
import os

openai.api_key = os.getenv("AZURE_OPENAI_KEY")
openai.api_base = os.getenv("AZURE_OPENAI_ENDPOINT")
openai.api_type = "azure"
openai.api_version = "2023-05-15"

DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT")

def run_custom_prompt(prompt_text, temperature=0.3):
    response = openai.ChatCompletion.create(
        engine=DEPLOYMENT_NAME,
        messages=[
            {"role": "system", "content": "You are a helpful assistant for analyzing project documents."},
            {"role": "user", "content": prompt_text}
        ],
        temperature=temperature,
        max_tokens=500
    )
    return response['choices'][0]['message']['content']
