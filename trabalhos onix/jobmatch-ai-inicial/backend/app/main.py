from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="JobMatch AI", version="0.1.0")

class MatchInput(BaseModel):
    skills: float = Field(ge=0, le=100)
    experience: float = Field(ge=0, le=100)
    education: float = Field(ge=0, le=100)
    location: float = Field(ge=0, le=100)
    others: float = Field(ge=0, le=100)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/matches/score")
def score(data: MatchInput) -> dict[str, float]:
    total = (data.skills * .45 + data.experience * .25 +
             data.education * .10 + data.location * .10 + data.others * .10)
    return {"score": round(total, 2)}
