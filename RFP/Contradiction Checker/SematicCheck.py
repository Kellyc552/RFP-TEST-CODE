import openai
import os

openai.api_key = os.getenv("AZURE_OPENAI_KEY")
openai.api_base = os.getenv("AZURE_OPENAI_ENDPOINT")
openai.api_type = "azure"
openai.api_version = "2023-05-15"

DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT")

def check_contradiction(statement1, statement2):
    prompt = (
        f"Do the following two statements contradict each other?\n\n"
        f"Statement 1: {statement1}\n"
        f"Statement 2: {statement2}\n\n"
        f"Answer with 'Yes' or 'No' and explain briefly."
    )

    response = openai.ChatCompletion.create(
        engine=DEPLOYMENT_NAME,
        messages=[
            {"role": "system", "content": "You are a contradiction detection assistant."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
        max_tokens=150
    )

    return response['choices'][0]['message']['content']
