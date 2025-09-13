# Zero to Hero Guide


## python env

```
python3 -m venv venv/

source venv/bin/activate

(venv) $ pip install -r requirements.txt

deactivate
```

## ollama

```
curl -fsSL https://ollama.com/install.sh | sh

ollama pull mixtral:8x7b

```

## usage

```
./rag -v query "what job did I work at in 2024?" --source ~/Documents
./rag query "what job did I work at in 2024?" --clean
```