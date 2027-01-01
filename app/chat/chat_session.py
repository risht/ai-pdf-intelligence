from dataclasses import dataclass

from app.rag.rag_pipeline import Answer

REWRITE_PROMPT = """Rewrite the last question so that it makes sense on its own.

Rules:
- Add any missing subject from the conversation, so that someone who has not
  seen it would understand the question.
  Example: after "What is the entry fee for adults?", the question
  "And for children?" becomes "What is the entry fee for children?"
- If the question is already clear on its own, return it unchanged.
- Do not answer the question. Return only the question.

Conversation:
{history}

Last question: {question}
Rewritten question:"""


@dataclass
class Turn:
    question: str
    answer: str


class ChatSession:

    def __init__(self, pipeline, llm, max_turns: int = 3):
        self.pipeline = pipeline
        self.llm = llm
        self.max_turns = max_turns
        self.history: list[Turn] = []
        self.searched_for = ""  # the question that was really searched

    def ask(self, question: str) -> Answer:
        self.searched_for = self._make_standalone(question)
        answer = self.pipeline.ask(self.searched_for)

        # Save this turn and keep only the most recent ones
        self.history.append(Turn(self.searched_for, answer.text))
        self.history = self.history[-self.max_turns:]
        return answer

    def clear(self) -> None:
        self.history = []

    def _make_standalone(self, question: str) -> str:
        # The first question has nothing before it, so use it as it is
        if not self.history:
            return question

        history = "\n".join(
            f"User: {turn.question}\nAssistant: {turn.answer}"
            for turn in self.history
        )
        rewritten = self.llm.generate(
            REWRITE_PROMPT.format(history=history, question=question)
        )
        return rewritten.strip() or question