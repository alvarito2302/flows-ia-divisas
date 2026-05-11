import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

from src.providers.openai_provider import OpenAILLMProvider
from src.graphs.currency_graph import run_currency_graph

load_dotenv()

router = APIRouter()


class CurrencyRequest(BaseModel):
    user_input: str
    bearer_token: str
    asset_id: str


@router.post("/convert")
def convert_currency(request: CurrencyRequest):
    try:
        provider = OpenAILLMProvider(
            bearer_token=request.bearer_token,
            asset_id=request.asset_id,
            llm_model=os.getenv("OPENAI_LLM_MODEL"),
            project_id=os.getenv("PROJECT_ID"),
        )

        llm = provider.get_llm(temperature=0)
        result = run_currency_graph(request.user_input, llm)

        return {
            "ok": True,
            "result": result.get("result", "")
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
