# install ollama
curl -fsSL https://ollama.com/install.sh | sh

# difference between ollama and llama3
Ollama is the software platform (the engine), while Llama 3 is the specific AI model (the brain).

Using ollama the models can be run in local

https://huggingface.co/blog/ngxson/make-your-own-rag

# Pull a opensource model 
ollama pull qwen2.5:3b

## To uninstall model & ollma 
ollama rm qwen2.5:3b --> for both english and tamil langu

llama3.2:1b --> For english only

qwen2.5:1.5b --> use 1.5GB of RAM (works in both language)


    ### 1. Stop and Disable the System Service
    ```bash
    sudo systemctl stop ollama
    sudo systemctl disable ollama
    sudo rm /etc/systemd/system/ollama.service
    ```

    ### 2. Remove Binary and Service Files
    ```bash
    sudo rm $(which ollama)
    sudo rm -r /usr/share/ollama
    sudo userdel ollama
    sudo groupdel ollama
    ```

    ### 3. Clear Downloaded Weights and Cached Configuration Data
    ```bash
    rm -rf ~/.ollama
    sudo rm -rf /usr/share/ollama
    ```
# To run the model in interactive mode
ollama run qwen2.5:3b
    The Ollama API is now available at 127.0.0.1:11434# RAG_Build

# Install pypdf, chromadb
Used chromadb for embedding. 
TODO: Integrate for generation