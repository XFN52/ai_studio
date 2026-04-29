import requests
import base64

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# Путь к твоей картинке
image_path = "1.jpeg" 
base64_image = encode_image(image_path)

url = "http://localhost:8000/v1/chat/completions"
payload = {
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Что на этой картинке?"},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                }
            ]
        }
    ]
}

response = requests.post(url, json=payload)
print(response.json()['choices'][0]['message']['content'])
