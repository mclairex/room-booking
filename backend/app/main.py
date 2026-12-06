from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Sala Livre API is running"}
