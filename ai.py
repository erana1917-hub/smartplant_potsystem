
import os
import requests
from dotenv import load_dotenv
import time

# Load API key from .env
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"

API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/"
    f"models/{MODEL_NAME}:generateContent"
)


def ask_gemini(question):

    if not GEMINI_API_KEY:
        return "Error: Gemini API key not found in .env file."

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY
    }

    data = {
        "contents": [
            {
                "parts": [
                    {"text": question}
                ]
            }
        ]
    }
    try:
        for attempt in range(3):

            response = requests.post(
                API_URL,
                headers=headers,
                json=data,
                timeout=60
            )

            if response.status_code in [429, 500, 502, 503, 504]:

                if attempt < 2:
                    wait_time = 2 ** (attempt + 1)
                    print(f"Gemini busy. Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue

            if response.status_code != 200:
                return f"Gemini API Error ({response.status_code}): {response.text}"

            result = response.json()
            return result["candidates"][0]["content"]["parts"][0]["text"]

        return "Gemini is temporarily unavailable. Please try again later."

    except requests.exceptions.Timeout:
        return "Error: Gemini request timed out."

    except requests.exceptions.RequestException as e:
        return f"Connection error: {e}"

    except (KeyError, IndexError, TypeError):
        return "Error: Could not read Gemini's response."

    except requests.exceptions.Timeout:
        return "Error: Gemini request timed out."

    except requests.exceptions.RequestException as e:
        return f"Connection error: {e}"

    except (KeyError, IndexError, TypeError):
        return "Error: Could not read Gemini's response."


# Test Gemini independently
if __name__ == "__main__":
    answer = ask_gemini("Give me three simple tips to care for a money plant.")
    print("\nGemini Response:\n")
    print(answer)
