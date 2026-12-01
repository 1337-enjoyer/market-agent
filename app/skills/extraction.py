from app.services.pdf_parser import parse_pdf
from app.services.text_parser import parse_text
from app.skills.registry import skill


@skill("extract_from_pdf")
async def extract_from_pdf(pdf_path: str, job_key: str) -> list[dict]:
    return await parse_pdf(pdf_path, job_key)


@skill("extract_from_text")
async def extract_from_text(text: str) -> list[dict]:
    return await parse_text(text)
