
from config import Config
try:
    from langchain_ollama import OllamaLLM
except ImportError:
    from langchain_community.llms import Ollama as OllamaLLM

import time

def verify_model():
    print(f"Testing model: {Config.LLM_MODEL}")
    print(f"Ollama Host: {Config.OLLAMA_HOST}")
    
    try:
        model = OllamaLLM(model=Config.LLM_MODEL, 
                         base_url=Config.OLLAMA_HOST,
                         temperature=0.7)
        
        print("Sending prompt: 'Hello, are you working?'")
        start_time = time.time()
        response = model.invoke("Hello, are you working?")
        end_time = time.time()
        
        print(f"\nResponse ({end_time - start_time:.2f}s):")
        print(response)
        print("\n✅ Model verification successful!")
        return True
        
    except Exception as e:
        print(f"\n❌ Model verification failed: {e}")
        return False

if __name__ == "__main__":
    verify_model()
