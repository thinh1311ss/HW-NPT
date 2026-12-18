from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
HELP_CENTER = "https://support.optisigns.com/api/v2/help_center/en-us/articles"
ARTICLE_COUNT = 200
CHUNK_WORDS = 450
OVERLAP_WORDS = 60
STORE_NAME = "kb-npt-sync-v1"
MODEL = "gpt-6-luna"
QUESTION = "How do I add a YouTube video?"
SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""
