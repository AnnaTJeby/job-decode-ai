from groq import Groq
from backend.app.rag import retrieve_documents
from backend.app.config import GROQ_API_KEY
client=Groq(
    api_key=GROQ_API_KEY
)
def ask_llm(prompt: str):
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        temperature=0,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )
    return response.choices[0].message.content
