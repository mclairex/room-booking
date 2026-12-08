from fastapi import FastAPI

from app.routers.auth import router as auth_router
from app.routers.room import router as room_router


app = FastAPI()

app.include_router(auth_router)
app.include_router(room_router)

@app.get("/")
def root():
    return {"message": "Sala Livre API is running"}
