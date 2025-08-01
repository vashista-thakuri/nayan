from langchain.llms import Ollama

model = Ollama(model="llama3.1:8b")
response = model("What is the capital of India?")
print(response)