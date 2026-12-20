from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from .agent import root_agent
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:8080"
    ],
    allow_methods=["POST"],
    allow_headers=["Content-Type"]
)


session_service = InMemorySessionService()

runner = Runner(
    agent=root_agent,
    app_name="hbntory",
    session_service=session_service
)

class QueryRequest(BaseModel):
    question: str

@app.post("/query")
async def query(request: QueryRequest):

    if not request.question.strip():
        raise HTTPException(
        status_code=400,
        detail="Question cannot be empty"
    )

    session = await session_service.create_session(
        app_name="hbntory",
        user_id="client"
    )

    message = types.Content(
        role="user",
        parts=[types.Part(text=request.question)]
    )

    answer = ""

    try:
        async for event in runner.run_async(
            user_id="client",
            session_id=session.id,
            new_message=message
        ):
            if event.is_final_response():
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text and not part.thought:
                            answer += part.text

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable"
        )
    
    finally:
        await session_service.delete_session(
            app_name="hbntory",
            user_id="client",
            session_id=session.id
        )
    
    if not answer.strip():
        raise HTTPException(
            status_code=502,
            detail="No response received from AI agent"
        )

    return {"answer": answer}
