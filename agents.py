"""
agents.py - Debate agent logic.
Each agent loads its markdown rule files, builds a system prompt with
retrieved RAG context, and calls gpt-4o to generate responses.
"""

import os
from pathlib import Path
from openai import OpenAI
from rag import extract_text, chunk_text, embed_texts, retrieve

# Project root (where app.py lives)
_BASE = Path(__file__).resolve().parent
# The .agent folder may be in a "My Agent" subdirectory
ROOT = _BASE / "My Agent" if (_BASE / "My Agent" / ".agent").exists() else _BASE

# Hardness → temperature mapping
HARDNESS_TEMP = {"Low": 0.4, "Medium": 0.6, "High": 0.8}

HARDNESS_INSTRUCTIONS = {
    "Low": "Use a constructive, respectful tone. Acknowledge the opponent's valid points before presenting your rebuttal.",
    "Medium": "Use a firm, direct tone. Offer minimal concessions and go straight to your counter-argument with strong evidence.",
    "High": "Use an aggressive, uncompromising tone. Challenge every premise the opponent raises. Demand evidence precision. Expose logical gaps and weaknesses.",
}


class DebateAgent:
    """A single debate agent (PRO or CON)."""

    def __init__(self, role: str, pdf_path: str, api_key: str,
                 chunk_size: int = 400, overlap: int = 80, top_k: int = 5):
        self.role = role          # "PRO" or "CON"
        self.api_key = api_key
        self.top_k = top_k
        self.client = OpenAI(api_key=api_key)

        # Extract, chunk, and embed the agent's PDF once
        text = extract_text(pdf_path)
        self.chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
        self.embeddings = embed_texts(self.chunks, api_key)

    # ---- markdown file loading (read fresh each turn) ---------------------

    def _read_file(self, rel_path: str) -> str:
        full = ROOT / rel_path
        if full.exists():
            return full.read_text(encoding="utf-8")
        return ""

    def _load_rules(self) -> dict:
        """Return dict of rule sections, read fresh from disk."""
        global_rules = self._read_file(".agent/rules/debate-rules.md")
        if self.role == "PRO":
            role_card = self._read_file(".agent/skills/debate-pro/SKILL.md")
            example = self._read_file(".agent/skills/debate-pro/examples/sample-pro-turn.md")
        else:
            role_card = self._read_file(".agent/skills/debate-con/SKILL.md")
            example = self._read_file(".agent/skills/debate-con/examples/sample-con-turn.md")
        return {"global": global_rules, "role_card": role_card, "example": example}

    # ---- system prompt assembly -------------------------------------------

    def _build_system_prompt(self, retrieved_chunks: list[str], hardness: str) -> str:
        rules = self._load_rules()
        hardness_instruction = HARDNESS_INSTRUCTIONS.get(hardness, HARDNESS_INSTRUCTIONS["Medium"])

        context_block = "\n---\n".join(retrieved_chunks) if retrieved_chunks else "(No relevant context retrieved.)"

        prompt = (
            f"{rules['global']}\n\n"
            f"---\n\n"
            f"{rules['role_card']}\n\n"
            f"---\n\n"
            f"## Hardness Instruction\n{hardness_instruction}\n\n"
            f"---\n\n"
            f"## Few-Shot Example\nFollow this format exactly:\n\n{rules['example']}\n\n"
            f"---\n\n"
            f"## Retrieved Evidence (from your PDF ONLY)\nUse ONLY the following passages to support your arguments. "
            f"Do not fabricate or invent evidence beyond these passages.\n\n{context_block}"
        )
        return prompt

    # ---- response generation ----------------------------------------------

    def generate_response(self, conversation_history: list[dict],
                          opponent_last_msg: str, hardness: str) -> str:
        """Full turn: retrieve → build prompt → call gpt-4o → return text."""
        # Retrieve relevant chunks using opponent's last message as query
        if opponent_last_msg:
            retrieved = retrieve(opponent_last_msg, self.chunks, self.embeddings,
                                 self.api_key, self.top_k)
        else:
            # Opening turn – retrieve using a generic query about the topic
            query = "capital punishment arguments evidence"
            retrieved = retrieve(query, self.chunks, self.embeddings,
                                 self.api_key, self.top_k)

        system_prompt = self._build_system_prompt(retrieved, hardness)

        messages = [{"role": "system", "content": system_prompt}]
        # Add full conversation history
        for turn in conversation_history:
            messages.append({"role": turn["role"], "content": turn["content"]})

        temperature = HARDNESS_TEMP.get(hardness, 0.6)

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=temperature,
            max_tokens=600,
        )
        return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Moderator Summary
# ---------------------------------------------------------------------------

def generate_moderator_summary(conversation_history: list[dict], api_key: str) -> str:
    """Generate a neutral 3-5 sentence summary of the full debate."""
    client = OpenAI(api_key=api_key)

    transcript = "\n\n".join(
        f"[{t['speaker']}]: {t['content']}" for t in conversation_history
    )

    system_prompt = (
        "You are a neutral debate moderator. You have just observed a structured debate "
        "on capital punishment between a PRO side and a CON side.\n\n"
        "Produce a balanced summary of the debate in exactly 3 to 5 sentences. "
        "Be fair to both sides. Highlight the strongest arguments from each. "
        "Do not take a side. Do not use bullet points. Write in clear, professional prose."
    )

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the full debate transcript:\n\n{transcript}"},
        ],
        temperature=0.4,
        max_tokens=400,
    )
    return response.choices[0].message.content.strip()
