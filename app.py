import uvicorn
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from api.v1.auth import route as auth_route
from api.webpage.webpage import router as page_route
app = FastAPI(title="Authentication")

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/", status_code=status.HTTP_200_OK)
def home():
    return {
        'msg':"Hello, I am good! How are you?🐼🐼"
    }
@app.get("/health", status_code=status.HTTP_200_OK)
async def health():
    response = {
        "greet": "welcome to authentication"
    }
    return response

app.include_router(auth_route)
app.include_router(page_route)

if __name__ == '__main__':
    uvicorn.run(app)