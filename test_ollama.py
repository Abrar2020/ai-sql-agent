
import json
import urllib.request
import urllib.error

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

payload = {
    "model": "qwen3:1.7b",
    "messages": [
        {
            "role": "user",
            "content": "Explain what SQL does in one sentence."
        }
    ],
    "stream": False,
    "options": {
        "temperature": 0
    }
}

request = urllib.request.Request(
    OLLAMA_URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(
        request, timeout=180
    ) as response:
        result = json.load(response)

    print("\nLOCAL AI RESPONSE:")
    print(result["message"]["content"])

except urllib.error.URLError as error:
    print("Cannot connect to Ollama:", error)
    print("Make sure Ollama is running.")

except Exception as error:
    print("An error occurred:", error)
