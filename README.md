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


### cli
```
./rag -v query "what job did I work at in 2024?" --source ~/Documents
./rag query "what job did I work at in 2024?" --clean
```

### api
https://fastapi.tiangolo.com/tutorial/

```
fastapi dev api.py
http://127.0.0.1:8000/query/?question=what%20job%20did%20I%20work%20at%20in%202024%3F&clean=false&source=~%2FDocuments
http://127.0.0.1:8000/clean
http://127.0.0.1:8000/clean/~%2FDocuments


# highly recommend this one for interactive API experience
http://127.0.0.1:8000/docs


# but there is also redoc
http://127.0.0.1:8000/redoc
```

#### docs

Highly recommend this one for interactive API experience
http://127.0.0.1:8000/docs


### frontend
```
cd ui
npm install
npm start
http://localhost:3000
```